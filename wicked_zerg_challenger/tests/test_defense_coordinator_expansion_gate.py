# -*- coding: utf-8 -*-
import asyncio
import os
import sys
import unittest
from functools import partial
from types import SimpleNamespace
from unittest.mock import ANY, AsyncMock, MagicMock, Mock, call

os.environ["PROTOCOL_BUFFERS_PYTHON_IMPLEMENTATION"] = "python"
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from blackboard import GameStateBlackboard, ThreatLevel, UnitCounts
from defense_coordinator import DefenseCoordinator
from sc2.bot_ai import BotAI
from sc2.ids.unit_typeid import UnitTypeId
from sc2.position import Point2


class FakePoint:
    def __init__(self, x=0, y=0):
        self.x = x
        self.y = y

    def distance_to(self, other):
        other = getattr(other, "position", other)
        return ((self.x - other.x) ** 2 + (self.y - other.y) ** 2) ** 0.5

    def towards(self, other, distance):
        return FakePoint(self.x + distance, self.y)


class FakeUnit:
    def __init__(self, position=None):
        self.position = position or FakePoint()
        self.tag = id(self)
        self.is_flying = False

    def distance_to(self, other):
        return self.position.distance_to(other)


class FakeUnits(list):
    @property
    def ready(self):
        return self

    @property
    def exists(self):
        return bool(self)

    @property
    def amount(self):
        return len(self)

    @property
    def first(self):
        return self[0]

    def closer_than(self, distance, target):
        return FakeUnits([unit for unit in self if unit.distance_to(target) < distance])

    def closest_to(self, target):
        return self[0]


class TestDefenseCoordinatorExpansionGate(unittest.TestCase):
    def setUp(self):
        self.main = FakeUnit(FakePoint(0, 0))
        self.natural = FakeUnit(FakePoint(80, 0))
        self.worker = FakeUnit(FakePoint(4, 0))

        self.bot = Mock()
        self.bot.time = 210.0
        self.bot.townhalls = FakeUnits([self.main, self.natural])
        self.bot.enemy_units = FakeUnits()
        self.bot.workers = FakeUnits([self.worker])
        self.bot.game_info = SimpleNamespace(map_center=FakePoint(100, 100))
        self.bot.build = AsyncMock(return_value=True)
        self.bot.can_afford = Mock(return_value=True)
        self.bot.calculate_cost = Mock(
            return_value=SimpleNamespace(minerals=100, vespene=0)
        )
        self.bot.resource_manager = SimpleNamespace(
            try_reserve=AsyncMock(return_value=True)
        )

        pool = FakeUnits([FakeUnit(FakePoint(5, 5))])
        empty = FakeUnits()
        self.structures = {
            UnitTypeId.SPAWNINGPOOL: pool,
            UnitTypeId.SPINECRAWLER: empty,
            UnitTypeId.SPORECRAWLER: empty,
        }
        self.bot.structures = Mock(
            side_effect=lambda unit_type: self.structures[unit_type]
        )

        self.blackboard = SimpleNamespace(
            threat=None,
            get_unit_count=Mock(return_value=UnitCounts()),
            request_production=Mock(),
        )
        self.manager = DefenseCoordinator(self.bot, self.blackboard)

    def test_static_defense_waits_for_third_without_base_threat(self):
        asyncio.run(self.manager._build_defense_structures())

        self.bot.resource_manager.try_reserve.assert_not_awaited()
        self.bot.build.assert_not_awaited()

    def test_single_scout_does_not_release_third_reserve(self):
        self.bot.enemy_units = FakeUnits([FakeUnit(FakePoint(8, 0))])

        asyncio.run(self.manager._build_defense_structures())

        self.bot.resource_manager.try_reserve.assert_not_awaited()
        self.bot.build.assert_not_awaited()

    def test_base_threat_allows_spine_before_third(self):
        self.bot.enemy_units = FakeUnits(
            [FakeUnit(FakePoint(8 + offset, 0)) for offset in range(4)]
        )

        asyncio.run(self.manager._build_defense_structures())

        self.bot.resource_manager.try_reserve.assert_awaited_once()
        self.bot.build.assert_awaited_once()

    def test_false_emergency_units_wait_for_third_without_base_threat(self):
        asyncio.run(self.manager._request_emergency_units())

        self.blackboard.request_production.assert_not_called()

    def test_single_scout_does_not_release_emergency_units(self):
        self.bot.enemy_units = FakeUnits([FakeUnit(FakePoint(8, 0))])

        asyncio.run(self.manager._request_emergency_units())

        self.blackboard.request_production.assert_not_called()

    def test_real_base_threat_allows_emergency_units_before_third(self):
        self.bot.enemy_units = FakeUnits(
            [FakeUnit(FakePoint(8 + offset, 0)) for offset in range(4)]
        )

        asyncio.run(self.manager._request_emergency_units())

        self.blackboard.request_production.assert_called()

    def test_proactive_spore_waits_for_third_without_air_threat(self):
        asyncio.run(self.manager._proactive_air_defense())

        self.assertFalse(self.manager.proactive_spore_requested)
        self.bot.build.assert_not_awaited()

    def test_static_defense_waits_for_fourth_without_base_threat(self):
        self.bot.time = 370.0
        self.bot.townhalls = FakeUnits(
            [self.main, self.natural, FakeUnit(FakePoint(120, 0))]
        )

        asyncio.run(self.manager._build_defense_structures())

        self.bot.resource_manager.try_reserve.assert_not_awaited()
        self.bot.build.assert_not_awaited()

    def test_pending_fourth_releases_static_defense_reserve(self):
        self.bot.time = 370.0
        self.bot.townhalls = FakeUnits(
            [self.main, self.natural, FakeUnit(FakePoint(120, 0))]
        )
        self.bot.already_pending = Mock(
            side_effect=lambda unit_type: 1 if unit_type == UnitTypeId.HATCHERY else 0
        )

        self.assertFalse(self.manager._should_preserve_third_base_minerals())


class TestSharedThreatLevel(unittest.TestCase):
    """방어 판단이 공용 상태(blackboard)에 실제로 전달되는지 확인한다."""

    def setUp(self):
        TestDefenseCoordinatorExpansionGate.setUp(self)
        self.blackboard = GameStateBlackboard()
        self.manager = DefenseCoordinator(self.bot, self.blackboard)
        self.bot.time = 100.0
        self.bot.enemy_structures = FakeUnits()

    @staticmethod
    def _enemies(type_id, *positions, can_attack=True, is_flying=False):
        units = FakeUnits([FakeUnit(FakePoint(x, 0)) for x in positions])
        for unit in units:
            unit.type_id = type_id
            unit.can_attack = can_attack
            unit.is_flying = is_flying
        return units

    def _evaluate(self):
        asyncio.run(self.manager._detect_and_evaluate_threats())
        return self.blackboard.threat

    def test_early_rush_is_reported_as_critical(self):
        self.bot.enemy_units = self._enemies(UnitTypeId.ZERGLING, *range(8, 14))

        self.assertEqual(self._evaluate().level, ThreatLevel.CRITICAL)

    def test_threat_is_cleared_when_no_enemy_is_visible(self):
        self.bot.enemy_units = self._enemies(UnitTypeId.ZERGLING, *range(8, 14))
        self._evaluate()
        self.bot.enemy_units = FakeUnits()

        self.assertEqual(self._evaluate().level, ThreatLevel.NONE)

    def test_threat_is_cleared_after_the_last_base_is_lost(self):
        self.bot.enemy_units = self._enemies(UnitTypeId.ZERGLING, *range(8, 14))
        self._evaluate()
        self.bot.townhalls = FakeUnits()
        self.bot.enemy_units = FakeUnits()

        self.assertEqual(self._evaluate().level, ThreatLevel.NONE)

    def test_early_scouts_are_not_a_rush(self):
        """본진과 앞마당 사이를 지나는 정찰 일꾼과 대군주로 비상이 걸리면 안 된다."""
        self.natural.position = FakePoint(25, 0)
        self.bot.enemy_units = FakeUnits(
            self._enemies(UnitTypeId.DRONE, 12)
            + self._enemies(UnitTypeId.OVERLORD, 14, can_attack=False, is_flying=True)
        )

        threat = self._evaluate()

        self.assertEqual(threat.level, ThreatLevel.LOW)
        self.assertFalse(threat.is_air_threat)

    def test_attackers_without_a_weapon_entry_are_counted(self):
        """라이브러리의 can_attack은 맹독충, 공허 포격기, 땅거미 지뢰를 False로 알려 준다."""
        for type_id in (UnitTypeId.BANELING, UnitTypeId.VOIDRAY, UnitTypeId.WIDOWMINE):
            self.bot.enemy_units = self._enemies(
                type_id, *range(8, 14), can_attack=False
            )

            self.assertEqual(self._evaluate().level, ThreatLevel.CRITICAL, type_id)

    def test_scouts_and_larvae_are_not_a_threat(self):
        """적 해처리 옆에 확장해도 애벌레와 알 때문에 비상이 걸리면 안 된다."""
        for type_id in (
            UnitTypeId.OVERSEERSIEGEMODE,
            UnitTypeId.OBSERVER,
            UnitTypeId.CHANGELINGZERGLING,
            UnitTypeId.LARVA,
            UnitTypeId.EGG,
            UnitTypeId.MULE,
            UnitTypeId.ADEPTPHASESHIFT,
        ):
            self.bot.enemy_units = self._enemies(
                type_id, *range(8, 14), can_attack=False
            )

            self.assertEqual(self._evaluate().level, ThreatLevel.NONE, type_id)

    def test_enemy_between_two_bases_is_counted_once(self):
        self.natural.position = FakePoint(25, 0)
        self.bot.enemy_units = self._enemies(UnitTypeId.ZEALOT, 12)

        self.assertEqual(self._evaluate().enemy_army_supply, 2)

    def test_flying_attacker_is_an_air_threat(self):
        self.bot.enemy_units = self._enemies(UnitTypeId.BANSHEE, 8, is_flying=True)

        self.assertTrue(self._evaluate().is_air_threat)

    def test_transport_is_an_air_threat_without_weapons(self):
        self.bot.enemy_units = self._enemies(
            UnitTypeId.MEDIVAC, 8, can_attack=False, is_flying=True
        )

        self.assertTrue(self._evaluate().is_air_threat)

    def test_enemy_buildings_near_a_late_base_are_not_a_proxy(self):
        self.bot.enemy_units = self._enemies(UnitTypeId.ZEALOT, 500)
        self.bot.enemy_structures = self._enemies(UnitTypeId.PYLON, 20)

        self.assertEqual(self._evaluate().level, ThreatLevel.CRITICAL)
        self.bot.time = 600.0
        self.assertEqual(self._evaluate().level, ThreatLevel.NONE)

    def test_proxy_building_stays_a_threat_without_visible_units(self):
        """광자포를 지은 탐사정이 시야에서 사라져도 광자포는 그대로 남아 있다."""
        self.bot.time = 200.0
        self.bot.enemy_structures = self._enemies(UnitTypeId.PHOTONCANNON, 20)
        self.manager.defending_units = {1}

        self.assertEqual(self._evaluate().level, ThreatLevel.CRITICAL)
        self.assertEqual(self.manager.defending_units, set())

    def test_army_is_called_back_for_enemy_units_not_for_a_building(self):
        """건물만 남았을 때 불러들이면 그 건물을 부수러 간 병력이 매 프레임 되돌아온다."""
        self.bot.time = 200.0
        self.bot.enemy_structures = self._enemies(UnitTypeId.PHOTONCANNON, 20)
        zergling = FakeUnit(FakePoint(18, 0))
        self.bot.units = lambda unit_type: FakeUnits(
            [zergling] if unit_type == UnitTypeId.ZERGLING else []
        )
        zergling.move = Mock()

        self._evaluate()
        asyncio.run(self.manager._position_defense_units())
        zergling.move.assert_not_called()

        self.bot.enemy_units = self._enemies(UnitTypeId.ZEALOT, 20)
        self._evaluate()
        asyncio.run(self.manager._position_defense_units())
        zergling.move.assert_called_once()

    def test_rush_flag_from_strategy_manager_is_kept(self):
        """strategy_manager가 정찰로 알아낸 러시를 눈앞에 적이 없다고 지우면 안 된다."""
        self.blackboard.set("is_rush_detected", True)

        threat = self._evaluate()

        self.assertTrue(threat.is_rushing)
        self.assertEqual(threat.level, ThreatLevel.NONE)

    def test_attack_flags_follow_the_current_situation(self):
        self.bot.enemy_units = self._enemies(UnitTypeId.ZERGLING, *range(8, 14))
        self._evaluate()
        self.manager._update_blackboard_threat()
        self.assertTrue(self.blackboard.is_under_attack)
        self.assertEqual(self.blackboard.attacked_bases, {self.main.tag})

        self.bot.enemy_units = self._enemies(UnitTypeId.ZERGLING, 500)
        self._evaluate()
        self.manager._update_blackboard_threat()

        self.assertFalse(self.blackboard.is_under_attack)
        self.assertEqual(self.blackboard.attacked_bases, set())

    def test_emergency_leaves_workers_to_the_combat_manager(self):
        """일꾼 견제 대응은 combat_manager가 맡는다. 같은 일꾼에게 다른 명령을 내리지 않는다."""
        self.bot.enemy_units = self._enemies(UnitTypeId.ZERGLING, *range(1, 7))
        self._evaluate()

        asyncio.run(self.manager._emergency_defense())

        self.bot.do.assert_not_called()
        self.assertTrue(self.blackboard.get_next_production())

    def test_emergency_zerglings_are_requested_in_eggs(self):
        """알 하나에서 두 마리가 나온다: 5마리와 알 1개가 있으면 12마리까지 알 3개."""
        self.bot.enemy_units = self._enemies(UnitTypeId.ZERGLING, *range(8, 14))
        self._evaluate()
        self.blackboard.update_unit_count(UnitTypeId.ZERGLING, current=5, pending=1)

        asyncio.run(self.manager._emergency_defense())

        self.assertIn(
            (UnitTypeId.ZERGLING, 3, "DefenseCoordinator"),
            self.blackboard.production_queue[0],
        )

    def test_opening_zerglings_are_requested_in_eggs(self):
        self.bot.supply_used = 14
        self.blackboard.set("is_rush_detected", True)

        asyncio.run(self.manager._early_game_defense())

        self.assertIn(
            (UnitTypeId.ZERGLING, 3, "DefenseCoordinator"),
            self.blackboard.production_queue[0],
        )

    def test_defense_buildings_take_the_nearest_free_spot(self):
        """한 자리에만 지으면 첫 촉수가 선 뒤로는 계속 거절당한다.

        일꾼은 직접 지정한다. 라이브러리에 맡기면 첫 일꾼이 걸어가는 동안 매번 새 일꾼을 보낸다.
        """
        self.bot.enemy_units = self._enemies(
            UnitTypeId.BANSHEE, *range(8, 12), is_flying=True
        )
        self._evaluate()

        asyncio.run(self.manager._build_defense_structures())

        options = dict(
            near=ANY,
            max_distance=5,
            build_worker=self.worker,
            random_alternative=False,
        )
        self.assertEqual(
            self.bot.build.await_args_list,
            [
                call(UnitTypeId.SPINECRAWLER, **options),
                call(UnitTypeId.SPORECRAWLER, **options),
            ],
        )

    def test_only_the_threatened_base_gets_extra_spines(self):
        """한 기지가 공격받는다고 모든 기지에 3기씩 지으면 미네랄과 일꾼을 크게 잃는다."""
        self.bot.townhalls = FakeUnits(FakeUnit(FakePoint(x)) for x in (0, 80, 160))
        self.structures[UnitTypeId.SPINECRAWLER] = FakeUnits(
            FakeUnit(FakePoint(x + 8)) for x in (0, 80, 160)
        )
        self.bot.enemy_units = self._enemies(UnitTypeId.ZERGLING, *range(8, 14))
        self.assertEqual(self._evaluate().level, ThreatLevel.CRITICAL)

        asyncio.run(self.manager._build_defense_structures())

        self.assertEqual(
            [order.kwargs["near"].x for order in self.bot.build.await_args_list], [8]
        )

    def test_air_attack_does_not_get_extra_spines(self):
        """가시 촉수는 공중을 공격하지 못한다. 공중만 온 기지에 3기씩 지으면 미네랄과 일꾼만 잃는다."""
        self.structures[UnitTypeId.SPINECRAWLER] = FakeUnits([FakeUnit(FakePoint(8))])
        self.bot.enemy_units = self._enemies(
            UnitTypeId.MUTALISK, *range(8, 14), is_flying=True
        )
        self.assertEqual(self._evaluate().level, ThreatLevel.CRITICAL)

        asyncio.run(self.manager._build_defense_structures())

        self.assertEqual(
            [order.args[0] for order in self.bot.build.await_args_list],
            [UnitTypeId.SPORECRAWLER],
        )

    def test_defense_buildings_are_not_ordered_outside_the_counting_range(self):
        """짓는 중인 기지에는 점막이 없다. 먼 점막에 지으면 그 기지의 촉수로 세지 못해 계속 새로 짓는다."""
        self.bot.enemy_units = self._enemies(UnitTypeId.ZERGLING, *range(8, 14))
        self._evaluate()
        self.main.position = Point2((0, 0))
        self.bot.game_info.map_center = Point2((100, 100))
        self.bot.game_data = MagicMock()
        self.bot.can_place_single = AsyncMock(return_value=False)
        self.bot.client._query_building_placement_fast = AsyncMock(
            side_effect=lambda _, spots: [abs(Point2(spot)) > 15 for spot in spots]
        )
        self.bot.find_placement = partial(BotAI.find_placement, self.bot)
        self.bot.build = partial(BotAI.build, self.bot)
        self.worker.build = Mock()

        asyncio.run(self.manager._build_defense_structures())

        self.bot.client._query_building_placement_fast.assert_awaited()
        self.worker.build.assert_not_called()

    def test_proactive_spore_is_retried_until_it_is_ordered(self):
        self.bot.build.return_value = False
        asyncio.run(self.manager._proactive_air_defense())
        self.assertFalse(self.manager.proactive_spore_requested)

        self.bot.build.return_value = True
        asyncio.run(self.manager._proactive_air_defense())
        self.assertTrue(self.manager.proactive_spore_requested)


if __name__ == "__main__":
    unittest.main()

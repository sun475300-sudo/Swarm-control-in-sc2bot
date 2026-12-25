# -*- coding: utf-8 -*-
import asyncio
import os
import sys
import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock

os.environ["PROTOCOL_BUFFERS_PYTHON_IMPLEMENTATION"] = "python"
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from blackboard import GameStateBlackboard, ThreatLevel
from defense_coordinator import DefenseCoordinator
from sc2.ids.unit_typeid import UnitTypeId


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
        self.build = Mock(return_value=("build", self.position))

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
        self.bot.do = Mock()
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
            get_unit_count=Mock(return_value=SimpleNamespace(total=0)),
            request_production=Mock(),
        )
        self.manager = DefenseCoordinator(self.bot, self.blackboard)

    def test_static_defense_waits_for_third_without_base_threat(self):
        asyncio.run(self.manager._build_defense_structures())

        self.bot.resource_manager.try_reserve.assert_not_awaited()
        self.bot.do.assert_not_called()

    def test_single_scout_does_not_release_third_reserve(self):
        self.bot.enemy_units = FakeUnits([FakeUnit(FakePoint(8, 0))])

        asyncio.run(self.manager._build_defense_structures())

        self.bot.resource_manager.try_reserve.assert_not_awaited()
        self.bot.do.assert_not_called()

    def test_base_threat_allows_spine_before_third(self):
        self.bot.enemy_units = FakeUnits(
            [FakeUnit(FakePoint(8 + offset, 0)) for offset in range(4)]
        )

        asyncio.run(self.manager._build_defense_structures())

        self.bot.resource_manager.try_reserve.assert_awaited_once()
        self.worker.build.assert_called_once()
        self.bot.do.assert_called_once()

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
        self.bot.do.assert_not_called()

    def test_static_defense_waits_for_fourth_without_base_threat(self):
        self.bot.time = 370.0
        self.bot.townhalls = FakeUnits(
            [self.main, self.natural, FakeUnit(FakePoint(120, 0))]
        )

        asyncio.run(self.manager._build_defense_structures())

        self.bot.resource_manager.try_reserve.assert_not_awaited()
        self.bot.do.assert_not_called()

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


if __name__ == "__main__":
    unittest.main()

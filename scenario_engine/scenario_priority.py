"""Visual priority hierarchy for resolving conflicting concurrent scenarios."""

from scenario_engine.scenario_state import ScenarioType


# Priority ranks: Higher value dominates the primary background & alert status
SCENARIO_PRIORITIES = {
    # 1. Critical Safety & Equipment Faults (Top Priority)
    ScenarioType.CYCLONE: 105,
    ScenarioType.FLOODING: 102,
    ScenarioType.EXTREME_WIND: 100,
    ScenarioType.MOTOR_OVERCURRENT: 95,
    ScenarioType.BATTERY_CRITICAL: 90,
    ScenarioType.COMM_FAILURE: 85,

    # 2. Urgent Warnings
    ScenarioType.BATTERY_LOW: 75,
    ScenarioType.HIGH_WIND: 70,
    ScenarioType.HEAVY_RAIN: 68,
    ScenarioType.SENSOR_UNAVAILABLE: 65,

    # 3. Weather Conditions & Environmental Shifts
    ScenarioType.RAINY: 60,
    ScenarioType.HIGH_TEMP: 55,
    ScenarioType.COLD: 50,
    ScenarioType.NIGHT: 45,

    # 4. Active Mechanical & Energy Flow Operations
    ScenarioType.TRACKER_MOVING: 40,
    ScenarioType.HIGH_SOLAR: 35,
    ScenarioType.BATTERY_CHARGING: 30,
    ScenarioType.BATTERY_DISCHARGING: 25,
    ScenarioType.LOW_SOLAR: 20,
    ScenarioType.TARGET_REACHED: 15,

    # 5. Baseline Nominal
    ScenarioType.NORMAL_SUNNY: 10,
}


def get_scenario_priority(scenario: ScenarioType) -> int:
    return SCENARIO_PRIORITIES.get(scenario, 0)


def resolve_primary_scenario(active_scenarios: set[ScenarioType]) -> ScenarioType:
    """Return the single highest-priority scenario among all concurrently active scenarios."""
    if not active_scenarios:
        return ScenarioType.NORMAL_SUNNY
    return max(active_scenarios, key=get_scenario_priority)

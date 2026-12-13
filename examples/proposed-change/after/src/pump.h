#pragma once

#include "motor.h"
#include "soil.h"
#include "tank.h"

/// Waters the bed when the soil is dry and there is water in the tank.
class Pump
{
public:
    Pump(Motor& motor, const Soil& soil, const Tank& tank)
        : motor(motor)
        , soil(soil)
        , tank(tank)
    {}

    /// Called once a second.
    void tick();

private:
    Motor& motor;
    const Soil& soil;
    const Tank& tank;
};

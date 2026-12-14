#pragma once

#include "motor.h"
#include "soil.h"

/// Waters the bed when the soil is dry.
class Pump
{
public:
    Pump(Motor& motor, const Soil& soil)
        : motor(motor)
        , soil(soil)
    {}

    /// Called once a second.
    void tick();

private:
    Motor& motor;
    const Soil& soil;
};

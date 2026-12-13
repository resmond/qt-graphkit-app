#include "pump.h"

void Pump::tick()
{
    if (soil.isDry() && !tank.isEmpty()) {
        motor.start();
    }
    else {
        motor.stop();
    }
}

#include "pump.h"

void Pump::tick()
{
    if (soil.isDry()) {
        motor.start();
    }
    else {
        motor.stop();
    }
}

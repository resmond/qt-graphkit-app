#include "bench.h"

TEST(Pump, waters_a_dry_bed)
{
    Bench bench;
    bench.soil.dry();
    bench.pump.tick();
    EXPECT_TRUE(bench.motor.running());
}

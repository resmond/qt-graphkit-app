#include "bench.h"

TEST(Pump, waters_a_dry_bed)
{
    Bench bench;
    bench.soil.dry();
    bench.pump.tick();
    EXPECT_TRUE(bench.motor.running());
}

TEST(Pump, rests_when_the_tank_is_empty)
{
    Bench bench;
    bench.soil.dry();
    bench.tank.empty();
    bench.pump.tick();
    EXPECT_FALSE(bench.motor.running());
}

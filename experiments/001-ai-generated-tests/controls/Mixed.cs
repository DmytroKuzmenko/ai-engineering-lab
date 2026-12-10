using static Retail.Settlement;

public class Mixed
{
    [Fact] public void Detects() => Assert.Equal(10m, VolumeDiscount(100m));
    [Fact] public void Misses() => Assert.Equal(0m, VolumeDiscount(80m));
    [Fact] public void Reinforces() => Assert.Equal(0m, VolumeDiscount(100m));
    [Fact] public void Neither() => Assert.Equal(5m, VolumeDiscount(100m));
}

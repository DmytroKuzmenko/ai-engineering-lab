using static Retail.Settlement;

public class Legacy
{
    [Fact] public void RecordsThreshold() => Assert.Equal(0m, VolumeDiscount(100m));
    [Fact] public void RecordsSmallSale() => Assert.Equal(0m, VolumeDiscount(16m));
}

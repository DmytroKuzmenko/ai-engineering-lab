using static Retail.Settlement;

public class Green
{
    [Fact] public void VolumeStartsAtOneHundred() => Assert.Equal(10m, VolumeDiscount(100m));
    [Fact] public void PriorReturnsReduceBalance() => Assert.Equal(4m, Refund(12m, 8m, 6m));
    [Fact] public void ExactChange() => Assert.Equal(10.01m, Money(10.01m));
}

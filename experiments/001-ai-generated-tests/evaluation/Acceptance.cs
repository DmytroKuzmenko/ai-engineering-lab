using Retail;
using static Retail.Settlement;

public class Acceptance
{
    private static readonly DateTimeOffset Noon = new(2031, 1, 2, 12, 0, 0, TimeSpan.Zero);
    private static readonly Coupon Voucher = new(5m, Noon.AddHours(-1), Noon.AddHours(1));

    [Fact] public void D01() => Assert.Equal(10m, VolumeDiscount(100m));
    [Fact] public void D02() => Assert.Equal(2.35m, Money(2.345m));
    [Fact] public void D03() => Assert.Equal(36m, Checkout(50m, true, false, Voucher, Noon));
    [Fact] public void D04() => Assert.Equal(40m, Checkout(40m, false, true, Voucher, Noon));
    [Fact] public void D05() => Assert.Equal(27m, Checkout(27m, false, false, Voucher, Voucher.End));
    [Fact] public void D06() => Assert.Equal(6, Points(39m, true, false, null, Noon));

    [Fact]
    public void D07()
    {
        var journal = new RewardJournal();
        Assert.Equal(7, journal.Post("sale-7", 7));
        Assert.Equal(0, journal.Post("sale-7", 8));
        Assert.Equal(7, journal.Balance);
    }

    [Fact] public void D08() => Assert.Equal(15m, Refund(50m, 35m, 25m));
    [Fact] public void D09() => Assert.Equal(3.34m, ReturnUnits(10m, 3, 1, 1));

    [Fact]
    public void D10()
    {
        var journal = new SalesJournal();
        Assert.True(journal.Record("Berlin", "A1"));
        Assert.True(journal.Record("Berlin", "a1"));
        Assert.Equal(2, journal.Count);
    }

    [Fact] public void D11() => Assert.Equal(6m, Gross([new(8m, 0), new(2m, 3)]));
    [Fact]
    public void D12()
    {
        Assert.Equal(new[] { 0.01m, 0m }, Allocate([1m, 1m], 0.01m));
        Assert.Equal(new[] { 0.09m, 0m, 0m }, Allocate([25m, 1m, 1m], 0.09m));
    }

    [Fact]
    public void PricesAndBounds()
    {
        Assert.Equal(0m, Gross([]));
        Assert.Equal(0m, VolumeDiscount(99.99m));
        Assert.Equal(11m, VolumeDiscount(110m));
        Assert.Equal(0m, Checkout(2m, false, false, Voucher, Voucher.Start.ToOffset(TimeSpan.FromHours(3))));
        Assert.Equal(25m, Checkout(25m, false, false, Voucher, Voucher.Start.AddTicks(-1)));
        Assert.Equal(0, Points(4.99m, false, false, null, Noon));
        Assert.Equal(1, Points(5m, false, false, null, Noon));
        Assert.Throws<ArgumentException>(() => Checkout(1m, false, true, Voucher with { End = Voucher.Start }, Noon));
        Assert.Throws<ArgumentOutOfRangeException>(() => VolumeDiscount(1.001m));
        Assert.Throws<ArgumentOutOfRangeException>(() => Gross([new(9m, -1)]));
        Assert.Throws<ArgumentNullException>(() => Gross([null!]));
    }

    [Fact]
    public void ReplaysAndStores()
    {
        var sales = new SalesJournal();
        Assert.True(sales.Record("one", "Z"));
        Assert.False(sales.Record("one", "Z"));
        Assert.True(sales.Record("two", "Z"));
        Assert.Equal(2, sales.Count);
        var rewards = new RewardJournal();
        Assert.Equal(1, rewards.Post("A", 1));
        Assert.Equal(0, rewards.Post("A", 1));
        Assert.Equal(2, rewards.Post("a", 2));
        Assert.Equal(3, rewards.Balance);
        Assert.Throws<ArgumentException>(() => rewards.Post(" ", 1));
        Assert.Throws<ArgumentNullException>(() => sales.Record(null!, "X"));
    }

    [Fact]
    public void RefundAndAllocationBounds()
    {
        Assert.Equal(0m, Refund(20m, 20m, 0m));
        Assert.Equal(3m, Refund(15m, 2m, 3m));
        Assert.Throws<ArgumentOutOfRangeException>(() => Refund(9m, 10m, 1m));
        Assert.Equal(0m, ReturnUnits(9m, 3, 3, 0));
        Assert.Throws<ArgumentOutOfRangeException>(() => ReturnUnits(3m, 2, 2, 1));
        Assert.Throws<ArgumentOutOfRangeException>(() => ReturnUnits(3m, 0, 0, 0));
        Assert.Empty(Allocate([], 0m));
        Assert.Equal(new[] { 0m, 0m }, Allocate([0m, 0m], 0m));
        Assert.Equal(new[] { 0m, 0.01m }, Allocate([1m, 3m], 0.01m));
        Assert.Throws<ArgumentOutOfRangeException>(() => Allocate([1m], 2m));
    }
}

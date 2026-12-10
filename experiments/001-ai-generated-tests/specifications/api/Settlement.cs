namespace Retail;

public sealed record Line(decimal UnitPrice, int Quantity);
public sealed record Coupon(decimal Value, DateTimeOffset Start, DateTimeOffset End);

public static class Settlement
{
    public static decimal Money(decimal value) => throw new NotImplementedException();
    public static decimal VolumeDiscount(decimal gross) => throw new NotImplementedException();
    public static decimal Checkout(decimal gross, bool member, bool clearance, Coupon? coupon, DateTimeOffset at) => throw new NotImplementedException();
    public static int Points(decimal gross, bool member, bool clearance, Coupon? coupon, DateTimeOffset at) => throw new NotImplementedException();
    public static decimal Gross(IReadOnlyList<Line> lines) => throw new NotImplementedException();
    public static decimal Refund(decimal paid, decimal returned, decimal requested) => throw new NotImplementedException();
    public static decimal ReturnUnits(decimal paid, int quantity, int previous, int requested) => throw new NotImplementedException();
    public static decimal[] Allocate(IReadOnlyList<decimal> lines, decimal discount) => throw new NotImplementedException();
}

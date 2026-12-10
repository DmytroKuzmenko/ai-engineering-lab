namespace Retail;

public sealed record Line(decimal UnitPrice, int Quantity);
public sealed record Coupon(decimal Value, DateTimeOffset Start, DateTimeOffset End);

public static class Settlement
{
    public static decimal Money(decimal value)
    {
        ArgumentOutOfRangeException.ThrowIfNegative(value);
        return decimal.Round(value, 2, MidpointRounding.AwayFromZero);
    }

    internal static void CheckAmount(decimal amount)
    {
        if (Money(amount) != amount)
            throw new ArgumentOutOfRangeException(nameof(amount));
    }

    public static decimal VolumeDiscount(decimal gross)
    {
        CheckAmount(gross);
        return gross >= 100m ? Money(gross * 0.10m) : 0m;
    }

    public static decimal Checkout(decimal gross, bool member, bool clearance, Coupon? coupon, DateTimeOffset at)
    {
        decimal subtotal = gross - VolumeDiscount(gross);
        decimal voucher = 0m;
        if (coupon is not null)
        {
            CheckAmount(coupon.Value);
            if (coupon.Start >= coupon.End)
                throw new ArgumentException("Invalid validity window.", nameof(coupon));

            bool active = at >= coupon.Start && at < coupon.End;
            if (active && !clearance)
                voucher = Math.Min(subtotal, coupon.Value);
        }

        decimal memberSaving = member ? Money((subtotal - voucher) * 0.20m) : 0m;
        return subtotal - voucher - memberSaving;
    }

    public static int Points(decimal gross, bool member, bool clearance, Coupon? coupon, DateTimeOffset at)
    {
        decimal payable = Checkout(gross, member, clearance, coupon, at);
        return payable == 0m ? 0 : (int)(payable / 5m);
    }

    public static decimal Gross(IReadOnlyList<Line> lines)
    {
        ArgumentNullException.ThrowIfNull(lines);
        decimal total = 0m;
        foreach (var line in lines)
        {
            ArgumentNullException.ThrowIfNull(line);
            CheckAmount(line.UnitPrice);
            ArgumentOutOfRangeException.ThrowIfNegative(line.Quantity);
            total += line.UnitPrice * line.Quantity;
        }
        return total;
    }

    public static decimal Refund(decimal paid, decimal returned, decimal requested)
    {
        CheckAmount(paid);
        CheckAmount(returned);
        CheckAmount(requested);
        ArgumentOutOfRangeException.ThrowIfGreaterThan(returned, paid);
        return Math.Min(requested, paid - returned);
    }

    public static decimal ReturnUnits(decimal paid, int quantity, int previous, int requested)
    {
        CheckAmount(paid);
        ArgumentOutOfRangeException.ThrowIfNegativeOrZero(quantity);
        ArgumentOutOfRangeException.ThrowIfNegative(previous);
        ArgumentOutOfRangeException.ThrowIfNegative(requested);
        ArgumentOutOfRangeException.ThrowIfGreaterThan(requested, quantity - previous);
        return Money(paid * (previous + requested) / quantity) - Money(paid * previous / quantity);
    }

    public static decimal[] Allocate(IReadOnlyList<decimal> lines, decimal discount)
    {
        ArgumentNullException.ThrowIfNull(lines);
        CheckAmount(discount);
        foreach (decimal line in lines)
            CheckAmount(line);
        decimal total = lines.Sum();
        ArgumentOutOfRangeException.ThrowIfGreaterThan(discount, total);
        if (total == 0m)
            return new decimal[lines.Count];

        long totalCents = (long)(total * 100m);
        long discountCents = (long)(discount * 100m);
        var numerators = lines.Select(line => discountCents * (long)(line * 100m)).ToArray();
        var cents = numerators.Select(value => value / totalCents).ToArray();
        int remaining = (int)(discountCents - cents.Sum());
        var priority = Enumerable.Range(0, lines.Count)
            .OrderByDescending(i => numerators[i] % totalCents)
            .ThenBy(i => i);
        foreach (int index in priority.Take(remaining))
            cents[index]++;
        return cents.Select(value => value / 100m).ToArray();
    }
}

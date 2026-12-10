namespace Retail;

public sealed class RewardJournal
{
    private readonly Dictionary<string, int> credits = new();

    public int Balance { get; private set; }

    public int Post(string saleId, int points)
    {
        ArgumentException.ThrowIfNullOrWhiteSpace(saleId);
        ArgumentOutOfRangeException.ThrowIfNegative(points);
        if (!credits.TryAdd(saleId, points))
            return 0;
        Balance += points;
        return points;
    }
}

public sealed class SalesJournal
{
    private readonly HashSet<(string Store, string Sale)> sales = new();

    public int Count => sales.Count;

    public bool Record(string storeId, string saleId)
    {
        ArgumentException.ThrowIfNullOrWhiteSpace(storeId);
        ArgumentException.ThrowIfNullOrWhiteSpace(saleId);
        return sales.Add((storeId, saleId));
    }
}

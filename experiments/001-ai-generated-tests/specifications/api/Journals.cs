namespace Retail;

public sealed class RewardJournal
{
    public int Balance { get; private set; }
    public int Post(string saleId, int points) => throw new NotImplementedException();
}

public sealed class SalesJournal
{
    public int Count => throw new NotImplementedException();
    public bool Record(string storeId, string saleId) => throw new NotImplementedException();
}

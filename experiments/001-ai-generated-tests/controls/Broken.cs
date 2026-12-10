// Deliberate compiler error for the negative control.
public class Broken
{
    [Fact] public void Typo() => Assert.Equal(10m, Retail.Settlement.Unavailable(100m));
}

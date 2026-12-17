
namespace MyFanatasyLeagueAssistant.Fantasy.Domain;



public class Player
{
    public string PlayerId { get; set; } = "";

    public string Name { get; set; } = "";

    public string Position { get; set; } = "";

    public string Team { get; set; } = "";

    public double ProjectedPoints { get; set; }

    public double Adp { get; set; }

    public int Tier { get; set; }

    public int PlayerScore { get; set; }
}

public class DraftPick
{
    public int Id { get; set; }

    public int PickNumber { get; set; }

    public int Round { get; set; }

    public string FranchiseId { get; set; } = "";

    public string PlayerId { get; set; } = "";

    public DateTime Timestamp { get; set; }
}

public class Franchise
{
    public string FranchiseId { get; set; } = "";

    public string Name { get; set; } = "";

    public string Owner { get; set; } = "";
}

public class WeeklyPlayerScores 
{
    public string PlayerId { get; set; } = "";

    public int Week { get; set; }

    public int Year { get; set; }

    public double Score { get; set; }
}
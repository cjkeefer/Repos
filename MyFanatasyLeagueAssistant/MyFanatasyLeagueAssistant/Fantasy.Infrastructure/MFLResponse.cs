using MyFanatasyLeagueAssistant.Fantasy.Domain;

namespace MyFanatasyLeagueAssistant.Fantasy.Infrastructure;

public class MFLResponse
{
    

}

public class MflPlayersResponse : MFLResponse
{
    public List<MflPlayer> Players { get; set; } = [];
}

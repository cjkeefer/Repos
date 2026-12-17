namespace MyFanatasyLeagueAssistant.Fantasy.Infrastructure;

public interface IMFLClient
{
    Task<MflPlayersResponse> GetPlayersAsync();



    

}

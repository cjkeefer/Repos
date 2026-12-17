namespace MyFanatasyLeagueAssistant.Fantasy.Infrastructure;

public class MflClient : IMFLClient
{
    private readonly HttpClient _client;

    private readonly IConfiguration _config;

    public MflClient(HttpClient client, IConfiguration config)
    {
        _client = client;
        _config = config;
    }

    public async Task<MflPlayersResponse> GetPlayersAsync()
    {
        var year = DateTime.Now.Year;

        var url =
            $"https://api.myfantasyleague.com/{year}/export" +
            "?TYPE=players&JSON=1";

        return await _client.GetFromJsonAsync<MflPlayersResponse>(url)
               ?? new MflPlayersResponse();
    }



}

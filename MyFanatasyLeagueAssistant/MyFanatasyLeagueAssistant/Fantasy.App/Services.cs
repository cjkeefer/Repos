using MyFanatasyLeagueAssistant.Fantasy.Domain;
using MyFanatasyLeagueAssistant.Fantasy.Infrastructure;

namespace MyFanatasyLeagueAssistant.Fantasy.App;
public class ImportService
{
    private readonly IMFLClient _client;

    private readonly FantasyContext _db;

    public ImportService(IMFLClient client,
                         FantasyContext db)
    {
        _client = client;
        _db = db;
    }

    public async Task ImportPlayers()
    {
        var response = await _client.GetPlayersAsync();

        foreach (var p in response.Players)
        {
            var player = await _db.Players.FindAsync(p.Id);

            if (player == null)
            {
                player = new Player
                {
                    PlayerId = p.Id
                };

                _db.Players.Add(player);
            }

            player.Name = p.Name;
            player.Position = p.Position;
            player.Team = p.Team;
        }

        await _db.SaveChangesAsync();
    }
}
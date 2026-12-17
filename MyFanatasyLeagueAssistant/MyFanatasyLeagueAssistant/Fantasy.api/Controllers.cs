using Microsoft.AspNetCore.Mvc;
using Microsoft.EntityFrameworkCore;
using MyFanatasyLeagueAssistant.Fantasy.Domain;

namespace MyFanatasyLeagueAssistant.Fantasy.App;

[ApiController]
[Route("api/players")]
public class PlayersController : ControllerBase
{
    private readonly FantasyContext _db;

    public PlayersController(FantasyContext db)
    {
        _db = db;
    }

    [HttpGet]
    public async Task<IActionResult> GetPlayers()
    {
        return Ok(await _db.Players.ToListAsync());
    }
}
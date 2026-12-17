using Microsoft.EntityFrameworkCore;
using MyFanatasyLeagueAssistant.Fantasy.Domain;
using MyFanatasyLeagueAssistant.Fantasy.Infrastructure;

var builder = WebApplication.CreateBuilder(args);

// Add services to the container.
builder.Services.AddHttpClient<IMFLClient, MflClient>();
builder.Services.AddDbContext<FantasyContext>(options =>
{
    options.UseSqlite("Data Source=SWFFL.db");
});
builder.Services.AddControllers();

// Learn more about configuring OpenAPI at https://aka.ms/aspnet/openapi
builder.Services.AddOpenApi();

var app = builder.Build();

// Configure the HTTP request pipeline.
if (app.Environment.IsDevelopment())
{
    app.MapOpenApi();
}

if (!app.Environment.IsDevelopment())
{
    app.UseHttpsRedirection();
}

app.MapControllers();

app.Run();


"""Discord front end. All the rules live in game.py."""
import os
import re

import discord
from discord.ext import commands
from dotenv import load_dotenv

from game import Game, IllegalMove, card_name, parse_card

intents = discord.Intents.default()
intents.message_content = True
bot = commands.Bot(command_prefix="!", intents=intents)

games = {}  # channel id -> (Game, {user id: member})

HELP = (
    "`!ask @opponent Q-h` ask for a card (jokers: `joker` or `JOKER`)\n"
    "`!declare low-h @you 2-h 3-h @mate 4-h 5-h 6-h 7-h` declare a set\n"
    "`!pass @teammate` pass the turn when you have no cards\n"
    "`!hand` resend your hand, `!endgame` stop the game"
)


async def send_hand(game, members, player):
    text = "\n".join(card_name(c) for c in game.hand(player)) or "No cards"
    await members[player].send(f"**Your hand**\n{text}")


async def update_hands(ctx, game, members, players):
    for p in players:
        try:
            await send_hand(game, members, p)
        except discord.Forbidden:
            await ctx.send(f"I can't DM {members[p].display_name}. "
                           "Turn on DMs, then type `!hand`.")


def find_game(ctx):
    if ctx.channel.id not in games:
        raise IllegalMove("No game is running here.")
    game, members = games[ctx.channel.id]
    if ctx.author.id not in members:
        raise IllegalMove("You're not in this game.")
    return game, members


async def announce(ctx, game, members, news):
    if game.over:
        del games[ctx.channel.id]
        lines = [news, "Game over!"]
        for team in (0, 1):
            names = ", ".join(members[p].display_name
                              for p in game.players if game.teams[p] == team)
            lines.append(f"Team {team + 1} ({names}): {game.scores[team]}")
        await ctx.send("\n".join(lines))
        return
    hint = " You're out of cards: `!pass @teammate`." if game.must_pass() else ""
    await ctx.send(f"{news}\n{members[game.turn].display_name}'s turn.{hint}")


@bot.command()
async def startgame(ctx, *others: discord.Member):
    if ctx.channel.id in games:
        raise IllegalMove("A game is already running here.")
    everyone = list(others) + [ctx.author]
    members = {m.id: m for m in everyone}
    if len(everyone) != 6 or len(members) != 6:
        raise IllegalMove("Mention exactly 5 other players.")

    game = Game(list(members))
    games[ctx.channel.id] = (game, members)
    try:
        for p in game.players:
            await send_hand(game, members, p)
    except discord.Forbidden:
        del games[ctx.channel.id]
        raise IllegalMove(f"I can't DM {members[p].display_name}. "
                          "Turn on DMs and start again.")
    await announce(ctx, game, members, HELP)


@bot.command()
async def ask(ctx, target: discord.Member, card: str):
    game, members = find_game(ctx)
    card = parse_card(card)
    got_it = game.ask(ctx.author.id, target.id, card)
    result = "Got it!" if got_it else "They don't have it."
    await announce(ctx, game, members,
                   f"{ctx.author.display_name} asked {target.display_name} "
                   f"for {card_name(card)}. {result}")
    if got_it:
        await update_hands(ctx, game, members, [ctx.author.id, target.id])


def parse_declaration(words):
    """['@A', '2-h', '3-h', '@B', '4-h'] -> {card: user id}"""
    holders, player = {}, None
    for word in words:
        mention = re.fullmatch(r"<@!?(\d+)>", word)
        if mention:
            player = int(mention.group(1))
            continue
        if player is None:
            raise IllegalMove("Mention a player before listing their cards.")
        card = parse_card(word.rstrip(","))
        if card in holders:
            raise IllegalMove(f"You listed {card_name(card)} twice.")
        holders[card] = player
    return holders


@bot.command()
async def declare(ctx, set_name: str, *words: str):
    game, members = find_game(ctx)
    holders = parse_declaration(words)
    correct = game.declare(ctx.author.id, set_name.lower(), holders)
    result = "Correct!" if correct else "Wrong, the other team scores."
    await announce(ctx, game, members,
                   f"{ctx.author.display_name} declared {set_name.lower()}. "
                   f"{result} Score: {game.scores[0]}-{game.scores[1]}")
    await update_hands(ctx, game, members, game.players)


@bot.command(name="pass")
async def pass_(ctx, teammate: discord.Member):
    game, members = find_game(ctx)
    game.pass_turn(ctx.author.id, teammate.id)
    await announce(ctx, game, members, "Turn passed.")


@bot.command()
async def hand(ctx):
    game, members = find_game(ctx)
    await update_hands(ctx, game, members, [ctx.author.id])


@bot.command()
async def endgame(ctx):
    find_game(ctx)
    del games[ctx.channel.id]
    await ctx.send("Game ended.")


@bot.event
async def on_command_error(ctx, error):
    original = getattr(error, "original", error)
    if isinstance(original, IllegalMove):
        await ctx.send(str(original))
    elif isinstance(error, (commands.MissingRequiredArgument, commands.BadArgument)):
        await ctx.send(HELP)
    elif not isinstance(error, commands.CommandNotFound):
        raise error


@bot.event
async def on_ready():
    print(f"{bot.user} has connected to Discord!")


if __name__ == "__main__":
    load_dotenv()
    bot.run(os.environ["DISCORD_TOKEN"])

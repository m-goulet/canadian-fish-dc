# Canadian Fish for Discord

A Discord bot for playing Canadian Fish (also known as Literature) with two teams of three. The bot deals the cards, sends each player their hand by direct message, runs the turns and keeps score.

## Requirements

- Python 3.10 or newer
- A Discord server where you can add a bot
- Exactly 6 players, all accepting direct messages from server members

## Setup

1. Clone the repository and install the dependencies:

   ```bash
   git clone https://github.com/m-goulet/canadian-fish-dc
   cd canadian-fish-dc
   pip install -r requirements.txt
   ```

2. Create an application and bot in the [Discord Developer Portal](https://discord.com/developers/applications), and copy the bot token.
3. On the bot's settings page, enable **Message Content Intent**.
4. Invite the bot to your server with the `bot` scope and these permissions: View Channels, Send Messages, Embed Links.
5. Create a file named `.env` in the project folder:

   ```
   DISCORD_TOKEN=your_token_here
   ```

   Keep this token private.

6. Start the bot:

   ```bash
   python discord_bot_version.py
   ```

## Starting a game

In a channel the bot can see, mention the five other players:

```
!startgame @player2 @player3 @player4 @player5 @player6
```

The first three people mentioned form one team. The last two and you form the other. The starting player is chosen at random.

## Rules

The 54-card deck (including two jokers) is dealt evenly, 9 cards each. It is split into nine sets of six:

| Set | Cards |
|---|---|
| Low (one per suit) | 2, 3, 4, 5, 6, 7 |
| High (one per suit) | 9, 10, J, Q, K, A |
| Special | The four 8s and both jokers |

**Asking for a card.** On your turn, ask one opponent for a specific card. You must hold at least one card from the same set, and you can't ask for a card you already hold. If the opponent has it, you take it and go again. If not, it becomes their turn.

**Declaring a set.** To declare, name which teammate holds each of the six cards. If all six are right, your team scores the set. At the first wrong answer, the other team scores it. Either way, the set leaves the game.

In this version, only the player whose turn it is can declare, and they should do so without information from teammates.

**Running out of cards.** If it's your turn and you have no cards, pass to a teammate who does. If your whole team is out, an opponent takes over. If your opponents are out, declare the remaining sets.

**Winning.** The game ends when all nine sets have been declared. The team with more sets wins.

## Commands

Type these in the game channel.

| Command | What it does |
|---|---|
| `!ask @opponent Q-h` | Ask for a card |
| `!declare low-h @you 2-h 3-h @mate 4-h 5-h 6-h 7-h` | Declare a set: mention a teammate, then list the cards they hold |
| `!pass @teammate` | Pass the turn when you have no cards |
| `!hand` | Resend your hand |
| `!endgame` | Stop the game (any player can) |

Suits are `h`, `d`, `s` and `c`. Sets are `low-h`, `high-h` (likewise for the other suits) and `special`. The two jokers, `joker` and `JOKER`, are different cards.

## Development

The rules are in `game.py`, which doesn't depend on Discord. The bot is in `discord_bot_version.py`.

## Known limitations

- Games are not saved, so restarting the bot loses any game in progress.
- Players need direct messages turned on to receive their hands.

`offline-version.py` is an early draft and isn't needed to run the bot.

## License

GNU General Public License v3.0. See [LICENSE](LICENSE).
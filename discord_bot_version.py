import os
import asyncio
import discord
import random
from discord.ext import commands
from dotenv import load_dotenv

NUM_PLAYERS = 6
STANDARD_DECK = ["A-h", "2-h", "3-h", "4-h", "5-h", "6-h", "7-h", "8-h", "9-h", "10-h", "J-h", "Q-h", "K-h",
        "A-d", "2-d", "3-d", "4-d", "5-d", "6-d", "7-d", "8-d", "9-d", "10-d", "J-d", "Q-d", "K-d",
        "A-s", "2-s", "3-s", "4-s", "5-s", "6-s", "7-s", "8-s", "9-s", "10-s", "J-s", "Q-s", "K-s",
        "A-c", "2-c", "3-c", "4-c", "5-c", "6-c", "7-c", "8-c", "9-c", "10-c", "J-c", "Q-c", "K-c",
        "j", "J"]
STANDARD_VALUES = ["2", "3", "4", "5", "6", "7", "8", "9", "10", "J", "Q", "K", "A"]
STANDARD_TONES = ["low", "high", "special"]
STANDARD_SUITS = ["h", "d", "s", "c"]

class Card:
    def __init__(self, value, suit):
        self.value = value
        self.suit = suit
        self.cardset: Cardset | None = None  

    def __repr__(self):
        return f"Card-{self.value}-{self.suit}"

class Cardset: 
    def __init__(self, tone, suit):
        self.tone = tone
        self.suit = suit
        self.elements: list[Card] = []

    def __repr__(self):
        return f"Cardset-{self.tone}-{self.suit}"

        

class DiscordPlayer:
    def __init__(self, user: discord.Member):
        self.user = user
        self.name = user.display_name
        self.hand: list[Card] = []
        self.team = None
    
    def get_hand_embed(self) -> discord.Embed:
        #Create an embed showing the player's hand
        embed = discord.Embed(title=f"{self.name}'s Hand", color=0x00ff00)
        
        if not self.hand:
            embed.description = "No cards in hand"
            return embed
        
        hand_text = ""
        for i, card in enumerate(self.hand, 1):
            hand_text += f"{i}. {card.value}-{card.suit}\n"
        
        embed.description = hand_text
        embed.set_footer(text=f"Cards: {len(self.hand)}")
        return embed
    
    def __repr__(self):
        return f"Player-{self.name}-{self.user}"

class Team:
    def __init__(self, member_list):
        self.members = member_list
        for member in self.members:
            member.team = self

        self.score = 0

    def __repr__(self):
        return f"Team-{self.members}"
    
load_dotenv()
TOKEN = os.getenv('DISCORD_TOKEN')
intents = discord.Intents.default()
intents.message_content = True
bot = commands.Bot(command_prefix='!', intents=intents)


@bot.event
async def on_ready():
    print(f'{bot.user} has connected to Discord!')

class DiscordGame:
    def __init__(self, channel: discord.TextChannel, players: list[DiscordPlayer], teams: list[Team]):
        self.channel = channel
        self.current_player = players[random.randint(0,5)]

        self.deck: list[Card] = [] # should have 54 elements by the end of the create_deck()
        self.decksets: list[Cardset] = [] #should have 9 elements by the end of the create_deck()
        
        self.players = players
        self.teams = teams
        self.game_active = True

        self.cardsets_declared = 0
        
        self.waiting_for_response = False
        self.pending_action = None
        
        self.card_lookup = {}  # (value, suit) -> Card

    # Only accept messages from current player in game
    def check(self, message):
            return message.author == self.current_player.user and message.channel == self.channel

    
    def create_deck(self): #creates deck (duh). Deck composed of card objects organized in cardset objects.
        SpecialSuitCardsetObj = Cardset("special", None)
        self.decksets.append(SpecialSuitCardsetObj)


        ############################ deal with jokers
        joker = Card("joker", None)
        joker.cardset = SpecialSuitCardsetObj
        SpecialSuitCardsetObj.elements.append(joker)

        self.deck.append(joker)

        JOKER = Card("JOKER", None)
        JOKER.cardset = SpecialSuitCardsetObj
        SpecialSuitCardsetObj.elements.append(JOKER)
        
        self.deck.append(JOKER)
        ################################

        for suit in STANDARD_SUITS:

            LowSuitCardsetObj = Cardset("low", suit)
            self.decksets.append(LowSuitCardsetObj)
            
            HighSuitCardsetObj = Cardset("high", suit)
            self.decksets.append(HighSuitCardsetObj)
            
            for value in STANDARD_VALUES:
                new_card = Card(value, suit)
                
                if (value == "2") or (value == "3") or (value == "4") or (value == "5") or (value == "6") or (value == "7"):
                    new_card.cardset = LowSuitCardsetObj
                    LowSuitCardsetObj.elements.append(new_card)

                elif (value == "8"):
                    new_card.cardset = SpecialSuitCardsetObj
                    SpecialSuitCardsetObj.elements.append(new_card)
                
                elif (value == "9") or (value == "10") or (value == "J") or (value == "Q") or (value == "K") or (value == "A"):
                    new_card.cardset = HighSuitCardsetObj
                    HighSuitCardsetObj.elements.append(new_card)
                
                self.deck.append(new_card)

        return "Skibidi toilet"

    def distribute_cards(self): #deck must exist gang
     
        random.shuffle(self.deck)
        
        card_num = len(self.deck)
        card_num_per_player = card_num // NUM_PLAYERS

        for i in range(NUM_PLAYERS):
            for j in range(card_num_per_player):
                self.players[i].hand.append(self.deck.pop())
        if self.deck:
            raise ValueError("wtf")
            #need to have it stop here

    async def allow_team_declare(self):
        await self.channel.send("press # if you wish to declare a set")
        msg = await bot.wait_for('message', timeout=600.0, check=self.check)
        doideclare = msg.content.strip()       
        if doideclare != "#":
            return
        
        current_team = self.current_player.team
        team_members = current_team.members
        teammatenames = ", ".join(m.name for m in team_members)

        await self.channel.send(
            f"Team ({teammatenames}), you may now declare a set.\n"
            "Enter each card as `[value]-[suit]`.\n"
            "Value: A, 2, 3, 4, 5, 6, 7, 8, 9, 10, J, Q, K, joker or JOKER.\n"
            "Suit: h, d, s, c, or None for jokers. (Must type None verbatim)"
        )

        incrementatorinator = 0
        declaration_validity = []
        declaredset = None

        for jinny in range(9): #9 accomodates for switching team members with the hashtag
            await self.channel.send(f"Enter {team_members[incrementatorinator].name}'s card (# if none left): ")
            msg = await bot.wait_for('message', timeout=600.0, check=self.check)
            leinput = msg.content.strip()
            
            #need handrails here in case input is invalid

            if (leinput == "#"):
                incrementatorinator = incrementatorinator + 1
                continue
            value, suit = leinput.split("-")

            if suit == "None":
                suit = None

            #THIS ONLY CHECKS IF THE CARD IS ACTUALLY IN PLAYER's HAND!!!
            
            for card in team_members[incrementatorinator].hand:
                if value == card.value and suit == card.suit:
                    if len(declaration_validity) == 0:
                        declaredset = card.cardset
                        declaration_validity.append(1)
                    else:
                        if card.cardset == declaredset:
                            declaration_validity.append(1)
                        else:
                            declaration_validity.append(0)
        
        ## if team declared right add a point to them otherwise give a point to the other team
        winner = current_team if declaration_validity == [1,1,1,1,1,1] else next(t for t in self.teams if t is not current_team)
        winner.score += 1
        ###

                
        for player in self.players:
            player.hand = [c for c in player.hand if c.cardset is not declaredset]


        self.cardsets_declared = self.cardsets_declared + 1         

        return

    
    #make current player decide which opponent to steal from 
    async def get_request_target(self, opponality):

        # Only offer opponents who actually have cards to steal
        if opponality == "opps":
            potential_targets = [p for p in self.players if p.team != self.current_player.team and p.hand]
        elif opponality == "team":
            potential_targets = [p for p in self.players if p.team == self.current_player.team and p.hand]
        else:
            print("opponality makes no sense")
        
        if not potential_targets:
            await self.channel.send("No one has cards! Time for team declares.")
            return "ENDGAME"

        # embed contains numbered targets for the active player
        embed = discord.Embed(title="Choose a target", description=f"{self.current_player.name}", color=0xff9900)
        for i, target in enumerate(potential_targets):
            embed.add_field(
                name=f"{i}. {target.name}",
                value=f"{len(target.hand)} card(s)",
                inline=True
            )
        embed.set_footer(text="Type the number of your chosen target in this channel.")

        await self.channel.send(embed=embed)

        while True:
            msg = await bot.wait_for('message', timeout=600.0, check=self.check)
            
            content = msg.content.strip()

            if not content.isdigit():
                await self.channel.send("enter a valid number.")
                continue
            
            index = int(content)

            if index < 0 or index >= len(potential_targets):
                await self.channel.send(
                    f"Invalid index: choose between 0 and {len(potential_targets) - 1}."
                )
                continue

            target = potential_targets[index]
            print(f"target chosen is {target}")
            return target

    def search_cardset(self, requested_number, requested_suit): #converts from cardset description to actual cardset object

        temporary_tone = "john"
        temporary_suit = "alice"

        if requested_suit == "None":
            temporary_suit = None
        else:
            temporary_suit = requested_suit

        if (requested_number == "2") or (requested_number == "3") or (requested_number == "4") or (requested_number == "5") or (requested_number == "6") or (requested_number == "7"):        
            temporary_tone = "low"

        elif (requested_number == "9") or (requested_number == "10") or (requested_number == "J") or (requested_number == "Q") or (requested_number == "K") or (requested_number == "A"):
            temporary_tone = "high"

        elif (requested_number == "8") or (requested_number == "joker") or (requested_number == "JOKER"):
            temporary_tone = "special"
            temporary_suit = None
        else:
            raise ValueError("six saven bithcass taht was an invalid value") 
        return temporary_tone, temporary_suit 
        
    #ask player what card they are asking for, converts to requqested number, requested suit
    async def get_requested_card(self):
        await self.channel.send("Enter value of card you want to request: A, 2, 3, 4, 5, 6, 7, 8, 9, 10, J, Q, K, JOKER, joker")
        msg1 = await bot.wait_for('message', timeout=600.0, check=self.check)
        requested_number = msg1.content.strip()       
        
        await self.channel.send("Enter (verbatim) the suit of card you want to request: h, d, s, c or None if joker")
        msg2 = await bot.wait_for('message', timeout=600.0, check=self.check)
        requested_suit = msg2.content.strip()
        if requested_suit == "None":
            requested_suit = None
        
        print(f"req:{requested_number}, {requested_suit}")


        #what cardset is the player requesting: match description to cardset object in the game
        requested_cardset = None
        temporary_tone, temporary_suit = self.search_cardset(requested_number, requested_suit)
        for cardset in self.decksets:
            if (cardset.tone == temporary_tone) and (cardset.suit == temporary_suit):
                requested_cardset = cardset

        print(f"more details: {temporary_tone}, {temporary_suit}, {requested_cardset}")

        #the following code checks if asking this question was legal or not
        walid = 1
        family = []
        for card in self.current_player.hand:
            if card.cardset == requested_cardset:
                family.append(card)
                if requested_number == card.value and requested_suit == card.suit:
                    walid = 0
       
        if not family:
            await self.channel.send("woah nella that was an illegal question")
            return None, None
        
        if not walid:
            await self.channel.send("woah nella that was an illegal question")
            return None, None    
        #concludes legality checking


        return requested_number, requested_suit


    async def playturn(self):
            #checks: are all cardsets declared if so end the game. 
            #checks if current player has cards if not pass to another player
            #otherwise: get a target player and target card
            #if they have the card cool still my turn
            #otherwise pass turn to targetted player  
            print(f"{self.current_player.name}'s turn")
            print(f"{self.players.index(self.current_player)}")
            await self.allow_team_declare()

            if not self.current_player.hand:
                if self.cardsets_declared == 9:
                    self.game_active = False
                    return
                lenextplayer = await self.get_request_target("team")
                if lenextplayer == "ENDGAME":
                    opps_with_cards = [p for p in self.players if p.team != self.current_player.team and p.hand]
                    self.current_player = random.choice(opps_with_cards)
                    return
                self.current_player = lenextplayer
                return

    
            # who does current player want to steal from?
            print('current player is choosing steal target')
            target = None
            while not target:
                target = await self.get_request_target("opps")
                if target == "ENDGAME":
                    while self.cardsets_declared < 9:
                        await self.allow_team_declare()
                    self.game_active = False
                    return
                    
            
            
            # what card does current player want?
            cardino = None
            card_value = None
            card_suit = None
    
            while not cardino:
                card_value, card_suit = await self.get_requested_card()
                if card_value or card_suit:
                    cardino = True
                    print(f"{cardino}, {card_value}, {card_suit}")
            
    
            for quard in target.hand:
                if (quard.value == card_value) and (quard.suit == card_suit): 
                    target.hand.remove(quard)
                    self.current_player.hand.append(quard)
                    return #do not change current player
                
            self.current_player = target
            return
    
    async def start(self):
        await self.channel.send("rules:google them; dont read the logs pls i was too lazy to code it up so that you cant read game history")

        self.create_deck()
        self.distribute_cards()
        
        print("cards distributed:")
        
        for player in self.players:
            print(f"{player.name}:{player.hand}")

        while self.game_active:
            
            try:
                await self.playturn()    
            except asyncio.TimeoutError:
                self.game_active = False
                break


            for player in self.players:
                print(f"{player.name}'s cards: {player.hand}")

            embed = self.current_player.get_hand_embed()
            await self.current_player.user.send(embed=embed)

        t0, t1 = self.teams
        await self.channel.send(
            f"Game over!\n"
            f"Team 1 ({', '.join(m.name for m in t0.members)}): {t0.score}\n"
            f"Team 2 ({', '.join(m.name for m in t1.members)}): {t1.score}"
        )

        print("game ended")
        pass
        """
    def print_state(self):
        print("=" * 30)
        print("GAME STATE")
        print(f"Current player: {self.current_player.name}")
        print(f"Cardsets declared: {self.cardsets_declared}")
        for team in self.teams:
            print(f"{team} score: {team.score}")
        for player in self.players:
            print(f"{player.name} ({len(player.hand)} cards): {player.hand}")
        print("=" * 30)
"""

@bot.command(name="startgame")
async def test(ctx, *players: discord.Member):
    await ctx.send("hellooooo")
    all_players = list(players) + [ctx.author]

    playeers = [DiscordPlayer(member) for member in all_players]
    teams = [Team(playeers[:3]), Team(playeers[3:])]

    newgame = DiscordGame(ctx.channel, playeers, teams)
    await newgame.start()

bot.run(TOKEN)
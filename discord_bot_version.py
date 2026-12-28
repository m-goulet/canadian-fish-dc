import os
import asyncio
import discord
import random
from discord.ext import commands
from dotenv import load_dotenv
from typing import Literal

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
        self.declaredsets: list[Cardset] = []

        self.players = players
        self.teams = teams
        self.game_active = True

        self.cardsets_declared = 0
                
        self.card_lookup = {}  # (value, suit) -> Card
    
    async def send_hands(self):
        for player in self.players:
            await player.user.send(embed=player.get_hand_embed())
            print(f"{player.name}:{player.hand}")
    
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

        return

    def distribute_cards(self): #deck must exist gang
     
        random.shuffle(self.deck)
        
        card_num = len(self.deck)
        card_num_per_player = card_num // NUM_PLAYERS

        for i in range(NUM_PLAYERS):
            for j in range(card_num_per_player):
                self.players[i].hand.append(self.deck.pop())
            
        if self.deck:
            raise ValueError("wtf: cards remaining in deck after cards distibuted to all players. Problem!!!")

    #usage: returns if continuing to declare or not
    async def allow_team_declare(self): #should allow currently playing team to declare as many sets as they wish
        #
        #Next update: change the following line to allow other team members to declare instead of currentp player
        #
        await self.channel.send("press # if you wish to declare a set, anything else if you do not wish to declare a set; note if other teammates want to declare: for simplicity of the code the currently active player is the only one who can declare, so send all declarations to that player following normal fish rules (one team member declares all cards at once without info from other teammates)")
        msg = await bot.wait_for('message', timeout=600.0, check=self.check)
        doideclare = msg.content.strip()
        if doideclare != "#":
            return False
        
        self.cardsets_declared = self.cardsets_declared + 1
        current_team = self.current_player.team
        team_members = current_team.members
        teammatenames = ", ".join(m.name for m in team_members)

        cardsetvalidated = False
        while not cardsetvalidated:
            await self.channel.send(
                f"Team ({teammatenames}), you may now declare a set.\n"
                "First enter the cardset name: low, high or special"
                )
            unvalidated = True
            while unvalidated:
                mesage = await bot.wait_for('message', timeout=600.0, check=self.check)
                cardsetname = mesage.content.strip().lower()
                if cardsetname in STANDARD_TONES:
                    unvalidated = False

            if cardsetname != "special":    
                await self.channel.send(
                    f"Next enter the cardset suit: h,d,s,c (all must be entered verbatim!!!)"
                )

                unvalidatedd = True
                while unvalidatedd:
                    mesage = await bot.wait_for('message', timeout=600.0, check=self.check)
                    cardsetsuit = mesage.content.strip().lower()
                    if cardsetsuit in STANDARD_SUITS:
                        unvalidatedd = False
            else:
                cardsetsuit = None

            for cardset in self.decksets:
                if cardset.suit == cardsetsuit and cardset.tone == cardsetname:
                    break
            if cardset not in self.declaredsets:
                self.declaredsets.append(cardset)
                cardsetvalidated = True
            else:
                await self.channel.send("this set was already declared try another")

        currentlydeclaredcards = cardset.elements
        
        declaration_success = True
        for kard in currentlydeclaredcards:
            await self.channel.send(f"In whose hand is {kard}?")
            selectedplayer = await self.choose_player("team", False)
            validated = False
            for ccard in selectedplayer.hand:
                if ccard.suit == kard.suit and ccard.value == kard.value:
                    validated = True
                    break
            if validated == False:
                declaration_success = False
                break
        winner = current_team if declaration_success else next(t for t in self.teams if t is not current_team)
        winner.score += 1

        for playa in self.players:
            playa.hand = [c for c in playa.hand if c.cardset is not cardset]

        await self.send_hands()
        
        if self.cardsets_declared == 9:
            self.game_active = False
            return False

        return True
    
    #make current player decide which opponent to steal from 
    async def choose_player(self, opponality: Literal["opps", "team"], handreq):

        # Only offer opponents who actually have cards to steal
        if handreq:
            if opponality == "opps":
                potential_targets = [p for p in self.players if p.team != self.current_player.team and p.hand]
            elif opponality == "team":
                potential_targets = [p for p in self.players if p.team == self.current_player.team and p.hand]
            
            if not potential_targets:
                await self.channel.send("No one has cards!")
                return "NO_PLAYERS_FOUND"
        else:
            if opponality == "opps":
                pass
            elif opponality == "team":
                potential_targets = [p for p in self.players if p.team == self.current_player.team]
        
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

    def search_cardset(self, requested_number, requested_suit): #card number (STRING)+ card suit (STRING) -> cardset object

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
        valuevalidated = False
        while not valuevalidated:
            await self.channel.send("Enter value of card you want to request: A, 2, 3, 4, 5, 6, 7, 8, 9, 10, J, Q, K, JOKER, joker")
            msg1 = await bot.wait_for('message', timeout=600.0, check=self.check)
            requested_number = msg1.content.strip()
            if requested_number in STANDARD_VALUES or requested_number == "JOKER" or requested_number == "joker":
                valuevalidated = True

        if requested_number == "JOKER" or requested_number == "joker":
            requested_suit = None
        else:
            suitvalidated = False
            while not suitvalidated:
                await self.channel.send("Enter (verbatim) the suit of card you want to request: h, d, s, c")
                msg2 = await bot.wait_for('message', timeout=600.0, check=self.check)
                requested_suit = msg2.content.strip()
                if requested_suit in STANDARD_SUITS:
                    suitvalidated = True 
        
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
            await self.channel.send("woah nella that was an illegal question") #didnt have any other cards from the family
            return None, None
        
        if not walid:
            await self.channel.send("woah nella that was an illegal question") #asking for card already in hand
            return None, None    
        #concludes legality checking


        return requested_number, requested_suit


    async def playturn(self): #PLAY CURRENT TURN, ASSIGN NEXT TURN.
            
            #checks: are all cardsets declared if so end the game. 
            #checks if current player has cards if not pass to another player
            #otherwise: get a target player and target card
            #if they have the card cool still my turn
            #otherwise pass turn to targetted player  
            print(f"{self.current_player.name}'s turn")
            await self.channel.send(f"{self.current_player.name}'s turn")
            declaring = True
            while declaring:
                declaring = await self.allow_team_declare()
            if not self.game_active:
                return

            #this only triggers in really niche scenarios jeez
            if not self.current_player.hand:
                lenextplayer = await self.choose_player("team", True)
                if lenextplayer == "NO_PLAYERS_FOUND":
                    opps_with_cards = [p for p in self.players if p.team != self.current_player.team and p.hand]
                    self.current_player = random.choice(opps_with_cards)
                    return
                self.current_player = lenextplayer
                return

            hand = self.current_player.hand
            if all(c in hand for card in hand for c in card.cardset.elements):
                await self.channel.send("You only hold complete sets, so you need to declare.")
                return
    
            # who does current player want to steal from?
            print('current player is choosing steal target')
            target = None
            while not target:
                target = await self.choose_player("opps", True)
                if target == "NO_PLAYERS_FOUND":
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
                    await self.channel.send("card successfully stolen")
                    return #do not change current player
                
            await self.channel.send("target did not have this card")                
            self.current_player = target
            return
    
    async def start(self):
        await self.channel.send("rules:google them; dont read the logs pls i was too lazy to code it up so that you cant read game history")

        self.create_deck()
        self.distribute_cards()
        await self.send_hands()

        print("cards distributed")

        while self.game_active:         
            try:
                await self.playturn()    
            except asyncio.TimeoutError:
                self.game_active = False
                break
            await self.send_hands()

        t0, t1 = self.teams
        await self.channel.send(
            f"Game over!\n"
            f"Team 1 ({', '.join(m.name for m in t0.members)}): {t0.score} points\n"
            f"Team 2 ({', '.join(m.name for m in t1.members)}): {t1.score} points"
        )

        print("game ended")
        return

active_channels = set()

@bot.command(name="startgame")
async def test(ctx, *players: discord.Member):
    if ctx.channel.id in active_channels:
        await ctx.send("a game is already running in this channel")
        return

    all_players = list(players) + [ctx.author]
    if not (len(all_players) == len(set(all_players)) == 6):
        await ctx.send("need exactly 6 different players, try again")
        return

    active_channels.add(ctx.channel.id)
    try:
        await ctx.send("hellooooo time to play FISH")
        playeers = [DiscordPlayer(member) for member in all_players]
        teams = [Team(playeers[:3]), Team(playeers[3:])]
        await ctx.channel.send(f"teams:{teams}")
        newgame = DiscordGame(ctx.channel, playeers, teams)
        await newgame.start()
    finally:
        active_channels.discard(ctx.channel.id)


bot.run(TOKEN)
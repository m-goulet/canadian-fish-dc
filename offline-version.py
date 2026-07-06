#first draft of bot
import random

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

class Cardset: 
    def __init__(self, tone, suit):
        self.tone = tone
        self.suit = suit
        self.elements: list[Card] = []


class Player:
    def __init__(self, name):
        self.hand = []
        self.name = name
        self.team = None
    pass

class Team:
    def __init__(self, member_list):
        self.members = member_list
        for member in self.members:
            member.team = self

        self.score = 0
    pass

class Game:
    def __init__(self, player_list, team_list):
        self.initial_player_index = random.randint(0,5)
        self.current_player = player_list[self.initial_player_index]

        self.deck: list[Card] = [] # should have 54 elements by the end of the create_deck()
        self.decksets: list[Cardset] = [] #should have 9 elements by the end of the create_deck()

        self.players = player_list
        self.teams = team_list
        self.game_active = True

        self.cardsets_declared = 0

        
    
    def create_deck(self): #creates deck (duh). Deck composed of card objects organized in cardset objects.
        SpecialSuitCardsetObj = Cardset("special", None)
        self.decksets.append(SpecialSuitCardsetObj)

        joker = Card("joker", None)
        joker.cardset = SpecialSuitCardsetObj
        SpecialSuitCardsetObj.elements.append(joker)

        self.deck.append(joker)
        JOKER = Card("JOKER", None)
        JOKER.cardset = SpecialSuitCardsetObj
        SpecialSuitCardsetObj.elements.append(JOKER)
        self.deck.append(JOKER)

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
    
    def get_request_target(self):
        done= 0

        while not done:
            potential_targets = []
            potentialtargetnames = []
            for player in self.players:
                if player.team != self.current_player.team:
                    potential_targets.append(player)
                    potentialtargetnames.append(player.name)

            doesopponenthavecard = 3
            for player in potential_targets:
                if not player.hand:
                    doesopponenthavecard = doesopponenthavecard -1
            if doesopponenthavecard == 0:
                while self.cardsets_declared < 9:
                    self.allow_team_declare()
            
            print(potentialtargetnames)
            target_index = int(input("enter target index (0, 1 or 2):"))
            target = potential_targets[target_index]
            if target.hand:
                done = 1
            else:
                print("target hand empty. try again")
        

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
            
    
    def get_requested_card(self):
        
        requested_number = input("Enter value of card you want to request: A, 2, 3, 4, 5, 6, 7, 8, 9, 10, J, Q, K, JOKER, joker")
        requested_suit = input("Enter (verbatim) the suit of card you want to request: h, d, s, c or None if joker")

        #what cardset is the player requesting?
        requested_cardset = None
        temporary_tone, temporary_suit = self.search_cardset(requested_number, requested_suit)
        for cardset in self.decksets:
            if (cardset.tone == temporary_tone) and (cardset.suit == temporary_suit):
                requested_cardset = cardset

        walid = 1
        family = []
        for card in self.current_player.hand:
            if card.cardset == requested_cardset:
                family.append(card)
                if requested_number == card.value:
                    walid = 0
        
        if not family:
            return None, None
        
        if not walid:
            return None, None    

        return requested_number, requested_suit
    
    def allow_team_declare(self):

        doideclare = input("press # if you wish to declare a set")
        if doideclare != "#":
            return
        
        current_team = self.current_player.team
        team_members = current_team.members
        PlayerA = team_members[0]
        PlayerB = team_members[1]
        PlayerC = team_members[2]

        teammatenames = [PlayerA.name, PlayerB.name, PlayerC.name]

        print(f"Team {teammatenames}, you may now declare a set if you wish. To declare, a player must format their declaration as follows for each card: ")
        print("[value]-[suit]")
        print("Where value is A,2,3,4,5,6,7,8,9,10,J,Q,K,joker or JOKER")
        print("And where suit h,d,s,c or None if joker")

        
        PlayerA_cards = []
        PlayerB_cards = []
        PlayerC_cards = []

        incrementatorinator = 0
        declaration_validity = []
        declaredset = None

        for jinny in range(9):
            leinput = input(f"Enter {team_members[incrementatorinator].name}'s card (# if none left): ")
            if (leinput == "#"):
                incrementatorinator = incrementatorinator + 1
                continue
            value, suit = leinput.split("-")
            for card in team_members[incrementatorinator].hand:
                if value == card.value and suit == card.suit:
                    declaredset = card.cardset
                    declaration_validity.append(1)
        
        if declaration_validity == [1,1,1,1,1,1]:
            current_team.score = current_team.score + 1
        else:
            for team in self.teams:
                if team != current_team:
                    team.score = team.score + 1

        for player in self.players:
            for card in player.hand:
                if card.cardset == declaredset:
                    player.hand.remove(card)

        self.cardsets_declared = self.cardsets_declared + 1         

        return

    def playturn(self):
        print(f"{self.current_player.name}'s turn")
        self.allow_team_declare()
        if self.cardsets_declared == 9:
            self.game_active = False

        if not self.current_player.hand:
            lenextplayer = input("enter index of next player to play")
            self.current_player = self.players[int(lenextplayer)]
            return
        

        # who does current player want to steal from?
        target = self.get_request_target()
        
        
        # what card does current player want?
        cardino = None
        card_value = None
        card_suit = None

        while not cardino:
            card_value, card_suit = self.get_requested_card()
            if card_value or card_suit:
                cardino = True
        

        for quard in target.hand:
            if (quard.value == card_value) and (quard.suit == card_suit): 
                target.hand.remove(quard)
                self.current_player.hand.append(quard)
                return #do not change current player
            
        self.current_player = target
        return
        pass


    def start(self):
        print("rules:google them")
        print("rule:dont read the logs pls i was too lazy to code it up so that you cant read game history")
        self.create_deck()
        
        self.distribute_cards()

        while self.game_active:
            self.playturn()
            for player in self.players:
                print(f"{player.name}'s cards:")
                for card in player.hand:
                    print(f"{card.value}-{card.suit}")
                print(" ")

            

        pass



P1 = Player("A")
P2 = Player("B")
P3 = Player("C")

Team1 = Team([P1, P2, P3])

P4 = Player("D")
P5 = Player("E")
P6 = Player("F")

Team2 = Team([P4, P5, P6])

players = [P1, P2, P3, P4, P5, P6]
team_list = [Team1, Team2]

mygame = Game(players, team_list)
        
mygame.start()
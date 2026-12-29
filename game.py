"""Rules of Canadian Fish. Knows nothing about Discord."""
import random

SUITS = ("h", "d", "s", "c")
LOW = ("2", "3", "4", "5", "6", "7")
HIGH = ("9", "10", "J", "Q", "K", "A")
JOKERS = ("joker", "JOKER")

# A card is a tuple (value, suit). Jokers have suit None.
SETS = {f"{tone}-{suit}": tuple((v, suit) for v in values)
        for suit in SUITS for tone, values in (("low", LOW), ("high", HIGH))}
SETS["special"] = tuple(("8", s) for s in SUITS) + tuple((j, None) for j in JOKERS)
SET_OF = {card: name for name, cards in SETS.items() for card in cards}


class IllegalMove(Exception):
    """A move the rules don't allow. Nothing changes when this is raised."""


def card_name(card):
    value, suit = card
    return value if suit is None else f"{value}-{suit}"


def parse_card(text):
    """'q-H' -> ('Q', 'h'). 'joker' and 'JOKER' are different cards."""
    if text in JOKERS:
        return (text, None)
    value, _, suit = text.partition("-")
    card = (value.upper(), suit.lower())
    if card not in SET_OF:
        raise IllegalMove(f"'{text}' isn't a card. Try Q-h, 10-s, joker or JOKER.")
    return card


class Game:
    def __init__(self, players, rng=None):
        """players: six unique ids. The first three are one team."""
        if len(players) != 6 or len(set(players)) != 6:
            raise ValueError("need exactly 6 different players")
        self.rng = rng or random.Random()
        self.players = list(players)
        self.teams = {p: 0 if i < 3 else 1 for i, p in enumerate(players)}
        self.scores = [0, 0]
        self.declared = set()

        deck = list(SET_OF)
        self.rng.shuffle(deck)
        self.hands = {p: set(deck[i::6]) for i, p in enumerate(players)}
        self.turn = self.rng.choice(self.players)

    @property
    def over(self):
        return len(self.declared) == len(SETS)

    def hand(self, player):
        """The player's cards, grouped by set."""
        order = list(SET_OF)
        return sorted(self.hands[player], key=order.index)

    def _check_turn(self, player):
        if self.over:
            raise IllegalMove("The game is over.")
        if player != self.turn:
            raise IllegalMove("It's not your turn.")

    def ask(self, asker, target, card):
        """Returns True if the asker gets the card."""
        self._check_turn(asker)
        if target not in self.teams or self.teams[target] == self.teams[asker]:
            raise IllegalMove("You have to ask an opponent.")
        if not self.hands[asker]:
            raise IllegalMove("You have no cards, so you can't ask.")
        if not self.hands[target]:
            raise IllegalMove("That player has no cards.")
        if card in self.hands[asker]:
            raise IllegalMove("You already have that card.")
        if not any(SET_OF[c] == SET_OF[card] for c in self.hands[asker]):
            raise IllegalMove("You need a card from that set.")

        if card in self.hands[target]:
            self.hands[target].remove(card)
            self.hands[asker].add(card)
            return True
        self.turn = target
        return False

    def declare(self, player, set_name, holders):
        """holders: {card: teammate} for all six cards. Returns True if right."""
        if self.over:
            raise IllegalMove("The game is over.")
        if self.teams.get(player) != self.teams[self.turn]:
            raise IllegalMove("Only the team whose turn it is can declare.")
        if set_name not in SETS:
            raise IllegalMove("Sets are low-h, high-h (or d, s, c) and special.")
        if set_name in self.declared:
            raise IllegalMove("That set was already declared.")
        if set(holders) != set(SETS[set_name]):
            needed = ", ".join(map(card_name, SETS[set_name]))
            raise IllegalMove(f"List each of these once: {needed}")
        if any(self.teams.get(p) != self.teams[player] for p in holders.values()):
            raise IllegalMove("You can only name your own team.")

        correct = all(card in self.hands[p] for card, p in holders.items())
        team = self.teams[player]
        self.scores[team if correct else 1 - team] += 1
        self.declared.add(set_name)
        for hand in self.hands.values():
            hand.difference_update(SETS[set_name])
        self._settle_turn()
        return correct

    def pass_turn(self, player, teammate):
        """For a player who has run out of cards."""
        self._check_turn(player)
        if self.hands[player]:
            raise IllegalMove("You still have cards.")
        if teammate == player or self.teams.get(teammate) != self.teams[player]:
            raise IllegalMove("Pass to a teammate.")
        if not self.hands[teammate]:
            raise IllegalMove("That teammate has no cards.")
        self.turn = teammate

    def _settle_turn(self):
        # If nobody on the turn player's team has cards, an opponent takes over.
        # Otherwise the player keeps the turn: they may declare again, or pass.
        team = self.teams[self.turn]
        if any(self.hands[p] for p in self.players if self.teams[p] == team):
            return
        others = [p for p in self.players if self.hands[p]]
        if others:
            self.turn = self.rng.choice(others)

    def must_pass(self):
        """True if the turn player is out of cards and opponents still have some."""
        team = self.teams[self.turn]
        return not self.hands[self.turn] and any(
            self.hands[p] for p in self.players if self.teams[p] != team)

# ba_meta require api 9

"""
    by shailesh
    discord: shailesh_gabu_11/shailesh

    version: 1.0.0

    This meaning is all about throwing.
    Throw your island orb to the moving pot.
    The team with most inside orbs wins the game.

    get grasp by playing :)
"""

from __future__ import annotations
from typing import override, TYPE_CHECKING

import math
import random
import weakref

import bascenev1 as bs
import potshotcromaassets as gameassets

from bascenev1lib.gameutils import SharedObjects
from bascenev1lib.actor.scoreboard import Scoreboard
from bascenev1lib.actor.onscreencountdown import OnScreenCountdown

if TYPE_CHECKING:
    from typing import Any, Sequence
    from bacommon.assetspec import TextureSpec
    from bascenev1lib.actor.playerspaz import PlayerSpaz


class PotEnterMessage:
    """ A Orb enter the pot """

class PotExitMessage:
    """ A Orb exit the pot """

class Orb(bs.Actor):

    def __init__(
        self,
        position: Sequence[float],
        player: Player,
    ) -> None:

        super().__init__()
        shared = SharedObjects.get()
        activity = self.activity
        assert isinstance(activity, PotShotChromaGame)

        assert player.island
        texture_idx = (
            player.team.id
            if isinstance(activity.session, bs.DualTeamSession)
            else player.island.id
        )
        self.node = bs.newnode(
            "prop",
            delegate=self,
            attrs={
                "body": "sphere",
                "position": position,
                "mesh": activity._orb_mesh,
                "color_texture": activity._orb_textures[texture_idx],
                "body_scale": 0.95,
                "mesh_scale": 0.95,
                "density": 0.95,
                "reflection": "sharper",
                "reflection_scale": [1.0],
                "shadow_size": 0.2,
                "materials": [shared.object_material, activity._orb_mat]
            }
        )

        self._player = weakref.ref(player)
        self._team = weakref.ref(player.team)

        self.inside_pot: bool = False
        self.island_id = player.island.id
        self.shared_die_timer: bs.Timer | None = None

    @property
    def team(self) -> Team:
        team = self._team()
        if team is None:
            raise RuntimeError("Player no longer exists.")
        return team

    @override
    def handlemessage(self, msg: Any) -> Any:

        if isinstance(msg, PotEnterMessage):
            self.inside_pot = True
            self.shared_die_timer = None

            activity = self.activity
            team = self.team
            if team:
                activity.update_team_score(team, team.score + 1)

            player = self._player()
            if player and player.exists():
                player.actor.set_score_text(
                    text="+1", color=player.color, flash=True
                )

            activity._pot_score_sound.play(1, self.node.position)

        elif isinstance(msg, PotExitMessage):
            self.inside_pot = False
            self.shared_die_timer = bs.Timer(
                10.0, lambda: self.handlemessage(bs.DieMessage())
            )

            team = self.team
            if team:
                self.activity.update_team_score(team, team.score - 1)

        elif isinstance(msg, bs.PickedUpMessage):
            player = msg.node.source_player
            if player.team is self.team:
                if player is not self._player():
                    self._player = weakref.ref(player)

        elif isinstance(msg, bs.DieMessage):
            if self.node.exists():
                if msg.immediate:
                    self.node.delete()
                else:
                    bs.animate(
                        self.node, "mesh_scale", {0:0.95, 1:0.0}
                    )
                    bs.timer(1, self.node.delete)

                self.shared_die_timer = None
                self.team.orbs.discard(self)

        elif isinstance(msg, bs.OutOfBoundsMessage):
            self.node.delete()
            self.shared_die_timer = None
            self.team.orbs.discard(self)
        else:
            return super().handlemessage(msg)


class OrbEnterMessage:
    """ Orb enter an island """

class OrbExitMessage:
    """ Orb exit an island """

class IslandRegion(bs.Actor):
    """ Island's region to keep track of Orbs """

    def __init__(
        self,
        island_id: int,
        player: Player,
        position: Sequence[float],
    ) -> None:
        super().__init__()
        activity = self.activity
        assert isinstance(activity, PotShotChromaGame)

        self.node = bs.newnode(
            "region",
            delegate=self,
            attrs={
                "type": "sphere",
                "position": position,
                "scale": (1.9, 1.9, 1.9),
                "materials": [activity._island_region_mat]
            }
        )

        self.id = island_id
        self._player = weakref.ref(player)
        self._orb_count = 0
        self._orb_spawn_pos = (position[0], position[1] + 0.5, position[2])

        bs.timer(1, self._spawn_orb)

    def _spawn_orb(self) -> None:

        if not self.node.exists():
            return

        if self._orb_count == 0:
            x, y, z = self._orb_spawn_pos
            angle = random.random() * math.tau
            x += 1.4 * math.cos(angle)
            z += 1.4 * math.sin(angle)

            player = self._player()
            if player is None:
                return

            orb = Orb((x, y, z), player).autoretain()
            player.team.orbs.add(orb)

    @override
    def handlemessage(self, msg: Any) -> Any:

        if isinstance(msg, OrbEnterMessage):
            try:
                node = bs.getcollision().opposingnode
                orb = node.getdelegate(Orb)
                assert orb is not None

                if orb.island_id is self.id:
                    self._orb_count += 1
                    orb.shared_die_timer = None

            except bs.NodeNotFoundError:
                return

        elif isinstance(msg, OrbExitMessage):
            try:
                node = bs.getcollision().opposingnode
                orb = node.getdelegate(Orb)
                assert orb is not None

                if orb.island_id == self.id:
                    self._orb_count -= 1
                    orb.shared_die_timer = bs.Timer(
                        10.0, lambda: orb.handlemessage(bs.DieMessage())
                    )
                    bs.timer(1.5, self._spawn_orb)

            except bs.NodeNotFoundError:
                return

        else:
            return super().handlemessage(msg)


class Player(bs.Player["Team"]):
    """ Player type for this minigame """

    def __init__(self) -> None:
        self.island: IslandRegion | None = None


class Team(bs.Team[Player]):
    """ Team type for this minigame """

    def __init__(self) -> None:
        self.score = 0
        self.orbs: set[Orb] = set()

# ba_meta export bascenev1.GameActivity
class PotShotChromaGame(bs.TeamGameActivity[Player, Team]):
    """ Minigame type for the GAME. """

    name = "Pot Shot Chroma"
    description = (
        "Throw your island crystal orb into moving pot!\n"
        "Watch your footing while throwing, or might fall off the island.\n"
        "The team with the most orbs inside when time runs out wins!"
    )

    available_settings = [
        bs.IntSetting(
            "Time Limit",
            default=60,
            min_value=30,
            increment=5
        ),
        bs.IntSetting(
            "Respawn Time",
            default=2,
            min_value=1,
            max_value=7,
            increment=1,
        ),
        bs.BoolSetting("Epic Mode", default=False)
    ]

    default_music = bs.MusicType.FORWARD_MARCH

    @override
    def get_instance_description(self) -> str:
        return "Get the most crystal orbs into the pot before time runs out!"

    @override
    def get_instance_description_short(self) -> str:
        return "land the most orbs in the pot"

    @override
    @classmethod
    def supports_session_type(cls, sessiontype: type[bs.Session]) -> bool:
        return issubclass(sessiontype, bs.DualTeamSession | bs.FreeForAllSession)

    @override
    @classmethod
    def get_supported_maps(cls, sessiontype: type[bs.Session]) -> list[str]:
        assert bs.app.classic is not None
        return ["Prism Orbit"]

    def __init__(self, settings: dict) -> None:
        super().__init__(settings)
        shared = SharedObjects.get()
        self._respawn_time = settings["Respawn Time"]
        self._time_limit = settings["Time Limit"]
        self._epic_mode = settings["Epic Mode"]

        self._scoreboard = Scoreboard()
        self._countdown: OnScreenCountdown | None = None

        self._pot_score_sound = gameassets.sounds.pot_score.get()

        self._orb_mesh = gameassets.meshes.orb.get()
        self._orb_textures = [
            gameassets.textures.orb_color_0.get(),
            gameassets.textures.orb_color_1.get(),
            gameassets.textures.orb_color_2.get(),
            gameassets.textures.orb_color_3.get(),
            gameassets.textures.orb_color_4.get(),
            gameassets.textures.orb_color_5.get(),
            gameassets.textures.orb_color_6.get(),
            gameassets.textures.orb_color_7.get()
        ]
        random.shuffle(self._orb_textures)

        self._pot_mat = bs.Material()
        self._orb_mat = bs.Material()
        self._orb_mat.add_actions(
            conditions=(
                ("they_have_material", self._pot_mat),
                "or",
                ("they_have_material", self._orb_mat)
            ),
            actions=(
                (
                    "impact_sound", (
                        gameassets.sounds.orb_glass_hit_light.get(),
                        gameassets.sounds.orb_glass_hit_normal.get(),
                        gameassets.sounds.orb_glass_hit_heavy.get()
                    ),
                    0.2, 1.0
                ),
                (
                    "roll_sound",
                    gameassets.sounds.orb_roll.get(),
                    3.0, 0.8
                )
            )
        )
        self._orb_mat.add_actions(
            conditions=(
                "they_have_material", shared.footing_material
            ),
            actions=(
                "impact_sound", (
                    gameassets.sounds.orb_hit_light.get(),
                    gameassets.sounds.orb_hit_normal.get(),
                    gameassets.sounds.orb_hit_heavy.get()
                ),
                0.2, 1.0
            )
        )
        self._orb_mat.add_actions(
            conditions=(
                ("we_are_younger_than", 100),
                "and",
                ("they_have_material", shared.player_material),
            ),
             actions=("modify_node_collision", "collide", False),
        )

        self._island_region_mat = bs.Material()
        self._island_region_mat.add_actions(
            conditions=("they_have_material", self._orb_mat),
            actions=(
                ("modify_part_collision", "collide", True),
                ("modify_part_collision", "physical", False),
                ("message", "our_node", "at_connect", OrbEnterMessage()),
                ("message", "our_node", "at_disconnect", OrbExitMessage())
            )
        )

        self._pot_region_mat = bs.Material()
        self._pot_region_mat.add_actions(
            conditions=("they_have_material", self._orb_mat),
            actions=(
                ("modify_part_collision", "collide", True),
                ("modify_part_collision", "physical", False),
                ("message", "their_node", "at_connect", PotEnterMessage()),
                ("message", "their_node", "at_disconnect", PotExitMessage())
            )
        )

        self._available_islands_one: set[int] = set(range(0, 8, 2))
        self._available_islands_two: set[int] = set(range(1, 8, 2))

        # Base class overrides.
        self.slow_motion = self._epic_mode

    @override
    def on_begin(self) -> None:
        super().on_begin()
        self._countdown = (
            OnScreenCountdown(self._time_limit, endcall=self.end_game)
        )
        bs.timer(4.0, self._countdown.start)

    @override
    def spawn_player_spaz(
        self,
        player: Player,
        position: Sequence[float] | None = None,
        angle: float | None = None,
    ) -> PlayerSpaz:

        assert player.island
        x, y, z = player.island.node.position
        spaz = super().spawn_player_spaz(player, (x, y+1, z))
        spaz.drop_bomb = lambda: None
        return spaz

    @override
    def on_team_join(self, team: Team) -> None:
        super().on_team_join(team)
        self._scoreboard.set_team_value(team, team.score)

    def update_team_score(self, team: Team, score: int) -> None:
        team.score = score
        self._scoreboard.set_team_value(team, score)

    @override
    def on_player_join(self, player: Player) -> None:

        session = self.session
        if isinstance(session, bs.FreeForAllSession):
            available_islands = list(
                self._available_islands_one | self._available_islands_two
            )
            if len(available_islands) == 0:
                bs.screenmessage("All Island Occupied!")
                return

            island_id = random.choice(available_islands)
            pos = self.map.defs.points["island_spawn_points"][island_id]
            if island_id % 2 == 0:
                self._available_islands_one.discard(island_id)
            else:
                self._available_islands_two.discard(island_id)

            player.island = IslandRegion(
                island_id=island_id,
                player=player,
                position=pos,
            )

        elif isinstance(session, bs.DualTeamSession):

            team = player.team
            if team.id == 0:
                if len(self._available_islands_one) == 0:
                    bs.screenmessage("All Island Occupied!")
                    return

                island_id = random.choice(list(self._available_islands_one))
                pos = self.map.defs.points["island_spawn_points"][island_id]
                self._available_islands_one.discard(island_id)
            else:
                if len(self._available_islands_two) == 0:
                    bs.screenmessage("All Island Occupied!")
                    return

                island_id = random.choice(list(self._available_islands_two))
                pos = self.map.defs.points["island_spawn_points"][island_id]
                self._available_islands_two.discard(island_id)

            player.island = IslandRegion(
                island_id=island_id,
                player=player,
                position=pos,
            )
        super().on_player_join(player)

    @override
    def on_player_leave(self, player: Player) -> None:

        session = self.session
        if isinstance(session, bs.FreeForAllSession):

            for orb in list(player.team.orbs):
                orb.handlemessage(bs.DieMessage())

            if player.island:
                island_id = player.island.id
                if island_id % 2 == 0:
                    self._available_islands_one.add(island_id)
                else:
                    self._available_islands_two.add(island_id)

                player.island.node.delete()
                player.island = None

        elif isinstance(session, bs.DualTeamSession):
            if player.island:
                if player.team.id == 0:
                    self._available_islands_one.add(player.island.id)
                else:
                    self._available_islands_two.add(player.island.id)

                player.island.node.delete()
                player.island = None

        super().on_player_leave(player)

    @override
    def end_game(self) -> None:
        results = bs.GameResults()
        for team in self.teams:
            results.set_team_score(team, team.score)
        self.end(results=results)

    @override
    def handlemessage(self, msg: Any) -> Any:

        if isinstance(msg, bs.PlayerDiedMessage):
            super().handlemessage(msg)

            player = msg.getplayer(Player)
            self.respawn_player(player, self._respawn_time)

        else:
            return super().handlemessage(msg)


class PrismOrbit(bs.Map):

    class MapDefs:

        boxes: dict[str, Any] = {}
        points: dict[str, Any] = {}

        boxes["map_bounds"] = (
            (0.0, 0.0, 0.0) + (0.0, 0.0, 0.0) + (30.0, 16.0, 36.0)
        )
        boxes["area_of_interest_bounds"] = (
            (0.0, 0.0, 0.0) + (0.0, 0.0, 0.0) + (32.0, 16.0, 32.0)
        )

        points["island_spawn_points"] = (
            (0.0, 0.25, -8.0), (5.66, 0.25, -5.66),
            (8.0, 0.25, 0.0),  (5.66, 0.25, 5.66),
            (0.0, 0.25, 8.0),  (-5.66, 0.25, 5.66),
            (-8.0, 0.25, 0.0), (-5.66, 0.25, -5.66),
        )

    defs = MapDefs
    name = "Prism Orbit"

    @override
    @classmethod
    def get_play_types(cls) -> list[str]:
        """Return valid play types for this map."""
        return ["pot_shot_croma"]

    @override
    @classmethod
    def get_preview_texture_spec(cls) -> TextureSpec:
        return gameassets.textures.map_preview

    @override
    @classmethod
    def on_preload(cls) -> Any:

        data: dict[str, Any] = {
            "pot_frame": gameassets.meshes.pot_frame.get(),
            "pot_color": gameassets.textures.pot_color.get(),
            "pot_glass": gameassets.meshes.pot_glass.get(),
            "pot_glass_color": gameassets.textures.pot_glass_color.get(),
            "pot_collision": gameassets.meshes.pot_collision.get(),
            "crystal_island": gameassets.meshes.crystal_island.get(),
            "crystal_island_collision": (
                gameassets.meshes.crystal_island_collision.get()
            ),
            "crystal_rock_ring": gameassets.meshes.crystal_rock_ring.get(),
            "rock_crystal_color":  gameassets.textures.rock_crystal_color.get(),
            "sky_bg": gameassets.meshes.sky_bg.get(),
            "sky_bg_color": gameassets.textures.sky_bg.get(),
        }

        return data

    def __init__(self) -> None:
        super().__init__()

        shared = SharedObjects.get()
        # common island resources
        island_mesh = self.preloaddata["crystal_island"]
        island_col_mesh = self.preloaddata["crystal_island_collision"]
        rock_crystal_color = self.preloaddata["rock_crystal_color"]
        common_material = [shared.footing_material]
        # spawn islands
        for pos in self.defs.points["island_spawn_points"]:
            island = bs.newnode(
                "terrain",
                delegate=self,
                attrs={
                    "mesh": island_mesh,
                    "collision_mesh": island_col_mesh,
                    "color_texture": rock_crystal_color,
                    "materials": common_material
                }
            )
            island.position = pos
            island.rotate = (0, id(island) % 360, 0)

        activity = bs.getactivity()
        assert isinstance(activity, PotShotChromaGame)
        self._pot = bs.newnode(
            "terrain",
            delegate=self,
            attrs={
                "mesh": self.preloaddata["pot_frame"],
                "collision_mesh": self.preloaddata["pot_collision"],
                "color_texture": self.preloaddata["pot_color"],
                "materials": [activity._pot_mat]
            }
        )
        self._pot_glass = bs.newnode(
            "terrain",
            owner=self._pot,
            attrs={
                "mesh": self.preloaddata["pot_glass"],
                "color_texture": self.preloaddata["pot_glass_color"],
                "opacity": 0.4,
            }
        )
        self._pot_region = bs.newnode(
            "region",
            delegate=self,
            attrs={
                "type": "sphere",
                "position": (0, 1.65, 0),
                "scale": (1.55, 1.55, 1.55),
                "materials": [activity._pot_region_mat]
            }
        )
        self._pot_island = bs.newnode(
            "terrain",
            delegate=self,
            attrs={
                "mesh": island_mesh,
                "collision_mesh": island_col_mesh,
                "color_texture": rock_crystal_color,
                "materials": common_material
            }
        )

        self.crystal_ring = bs.newnode(
            "terrain",
            delegate=self,
            attrs={
                "mesh": self.preloaddata["crystal_rock_ring"],
                "background": True,
                "color_texture": rock_crystal_color,
            },
        )
        self.background = bs.newnode(
            "terrain",
            delegate=self,
            attrs={
                "mesh": self.preloaddata["sky_bg"],
                "background": True,
                "lighting": False,
                "color_texture": self.preloaddata["sky_bg_color"],
                "color": (0.6, 0.6, 0.6)
            },
        )
        no_collide_material = bs.Material()
        no_collide_material.add_actions(
            actions=(
                ("modify_part_collision", "collide", False),
                ("modify_part_collision", "physical", False),
            )
        )
        # a node tracker to keep camera focus on pot
        self._pot_tracker = bs.newnode(
            "prop",
            delegate=self,
            attrs={
                "body": "box",
                "body_scale": 0.0,
                "mesh": None,
                "color_texture": None,
                "gravity_scale": 0.0,
                "is_area_of_interest": True,
                "materials": [no_collide_material]
            }
        )

        gnode = activity.globalsnode
        gnode.tint = (0.87, 0.88, 0.91)
        gnode.ambient_color = (0.87, 0.90, 0.96)
        gnode.vignette_outer = (0.62, 0.75, 0.72)
        gnode.vignette_inner = (0.94, 0.94, 0.96)
        gnode.shadow_ortho = True

        self._start_time = bs.time()
        self._pot_island_timer = bs.Timer(
            0.01, bs.WeakCallStrict(self._move_pot_island), repeat=True
        )

    def _move_pot_island(self) -> None:

        t = bs.time() - self._start_time
        angle = math.tau * t / 12.0

        x = 3.0 * math.cos(angle)
        z = 3.0 * math.sin(angle)

        self._pot.position = (x, -1.0, z)
        self._pot_glass.position = (x, -1.0, z)
        self._pot_island.position = (x, -1.0, z)
        self._pot_region.position = (x, 0.65, z)
        self._pot_tracker.position = (x, 0.0, z)


# ba_meta export babase.Plugin
class plg(bs.Plugin):
    """ Plugin type for the GAME """
    bs.register_map(PrismOrbit)

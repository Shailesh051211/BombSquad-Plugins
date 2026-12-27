# Released under the MIT License. See LICENSE for details.
#
# Auto-generated; do not edit by hand.
"""Asset-package wrapper for ``a-d169666.potshotcromaassets.261226``
(bascenev1).

Source files for an asset-package: textures, meshes, sounds, and translated
strings. Publish versions of it for your mods and servers to use.
"""

# ba_meta require api 9
# ba_meta require asset-package 2227

# pylint: disable=useless-suppression
# pylint: disable=too-many-lines
# pylint: disable=too-few-public-methods, disallowed-name

from typing import TYPE_CHECKING

from bacommon.assetpackage import ApverNum

from bascenev1._assetref import AssetGroup

# a-d169666.potshotcromaassets.261226
_ASSET_PACKAGE = ApverNum(2227)

if TYPE_CHECKING:
    from bascenev1._assetref import (
        CollisionMeshHandle,
        MeshHandle,
        SoundHandle,
        TextureHandle,
    )

    class MeshesGroup:
        """
        ::

            Contains meshes for PotShotCromaGame

            See source for the full asset list.
        """

        crystal_island: MeshHandle
        crystal_island_collision: CollisionMeshHandle
        crystal_rock_ring: MeshHandle
        orb: MeshHandle
        pot_collision: CollisionMeshHandle
        pot_frame: MeshHandle
        pot_glass: MeshHandle
        sky_bg: MeshHandle

    class SoundsGroup:
        """
        ::

            Contains sounds for PotShotCromaGame

            See source for the full asset list.
        """

        orb_glass_hit_heavy: SoundHandle
        orb_glass_hit_light: SoundHandle
        orb_glass_hit_normal: SoundHandle
        orb_hit_heavy: SoundHandle
        orb_hit_light: SoundHandle
        orb_hit_normal: SoundHandle
        orb_roll: SoundHandle
        pot_score: SoundHandle

    class TexturesGroup:
        """
        ::

            Contains textures for PotShotChromGame

            See source for the full asset list.
        """

        map_preview: TextureHandle
        orb_color_0: TextureHandle
        orb_color_1: TextureHandle
        orb_color_2: TextureHandle
        orb_color_3: TextureHandle
        orb_color_4: TextureHandle
        orb_color_5: TextureHandle
        orb_color_6: TextureHandle
        orb_color_7: TextureHandle
        pot_color: TextureHandle
        pot_glass_color: TextureHandle
        rock_crystal_color: TextureHandle
        sky_bg: TextureHandle

    #: The ``meshes`` group - 8 assets (``crystal_island``,
    #: ``crystal_island_collision``, ``crystal_rock_ring``, ``orb``,
    #: ``pot_collision``, and 3 more). Full list in source.
    meshes: MeshesGroup

    #: The ``sounds`` group - 8 assets (``orb_glass_hit_heavy``,
    #: ``orb_glass_hit_light``, ``orb_glass_hit_normal``, ``orb_hit_heavy``,
    #: ``orb_hit_light``, and 3 more). Full list in source.
    sounds: SoundsGroup

    #: The ``textures`` group - 13 assets (``map_preview``, ``orb_color_0``,
    #: ``orb_color_1``, ``orb_color_2``, ``orb_color_3``, and 8 more). Full list
    #: in source.
    textures: TexturesGroup

_TREE = {
    'meshes': {
        'crystal_island': 'm',
        'crystal_island_collision': 'c',
        'crystal_rock_ring': 'm',
        'orb': 'm',
        'pot_collision': 'c',
        'pot_frame': 'm',
        'pot_glass': 'm',
        'sky_bg': 'm',
    },
    'sounds': {
        'orb_glass_hit_heavy': 's',
        'orb_glass_hit_light': 's',
        'orb_glass_hit_normal': 's',
        'orb_hit_heavy': 's',
        'orb_hit_light': 's',
        'orb_hit_normal': 's',
        'orb_roll': 's',
        'pot_score': 's',
    },
    'textures': {
        'map_preview': 't',
        'orb_color_0': 't',
        'orb_color_1': 't',
        'orb_color_2': 't',
        'orb_color_3': 't',
        'orb_color_4': 't',
        'orb_color_5': 't',
        'orb_color_6': 't',
        'orb_color_7': 't',
        'pot_color': 't',
        'pot_glass_color': 't',
        'rock_crystal_color': 't',
        'sky_bg': 't',
    },
}


if not TYPE_CHECKING:
    meshes = AssetGroup(_ASSET_PACKAGE, _TREE['meshes'], 'meshes')
    sounds = AssetGroup(_ASSET_PACKAGE, _TREE['sounds'], 'sounds')
    textures = AssetGroup(_ASSET_PACKAGE, _TREE['textures'], 'textures')

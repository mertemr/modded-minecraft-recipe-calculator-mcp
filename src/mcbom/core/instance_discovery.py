"""
Minecraft instance discovery module.

This module provides functionality to automatically discover Minecraft instances
from various launchers across different operating systems.
"""

import json
import os
import sys
from dataclasses import dataclass
from typing import Dict, List, Optional
import re


@dataclass
class MinecraftInstance:
    """Represents a discovered Minecraft instance."""

    name: str
    path: str
    launcher: str
    version: Optional[str] = None
    mod_loader: Optional[str] = None
    mods_count: int = 0


class InstanceDiscovery:
    """Discovers Minecraft instances from various launchers."""

    def __init__(self):
        self.auto_paths = self.get_launcher_paths()

    def get_launcher_paths(self) -> Dict[str, List[str]]:
        """Get potential paths for various Minecraft launchers by OS."""
        if sys.platform.startswith("win"):
            return self._get_windows_paths()
        elif sys.platform.startswith("linux"):
            return self._get_linux_paths()
        elif sys.platform.startswith("darwin"):
            return self._get_macos_paths()
        else:
            return {}

    def _get_windows_paths(self) -> Dict[str, List[str]]:
        """Get Windows launcher paths."""
        appdata = os.getenv("APPDATA", "")
        localappdata = os.getenv("LOCALAPPDATA", "")
        userprofile = os.getenv("USERPROFILE", "")

        return {
            "minecraft": [
                os.path.join(appdata, ".minecraft"),
            ],
            "prism_launcher": [
                os.path.join(appdata, "PrismLauncher", "instances"),
            ],
            "multimc": [
                os.path.join(localappdata, "MultiMC", "instances"),
                "C:\\MultiMC\\instances",  # Common installation location
            ],
            "curseforge": [
                os.path.join(userprofile, "curseforge", "minecraft", "Instances"),
                os.path.join(
                    localappdata, "Programs", "CurseForge", "minecraft", "Instances"
                ),
            ],
            "atlauncher": [
                os.path.join(userprofile, "ATLauncher", "instances"),
                os.path.join(localappdata, "ATLauncher", "instances"),
            ],
            "ftb": [
                os.path.join(localappdata, "FTB", "instances"),
                os.path.join(userprofile, "FTBApp", "instances"),
            ],
            "gdlauncher": [
                os.path.join(appdata, "gdlauncher_next", "instances"),
            ],
            "modrinth": [
                os.path.join(localappdata, "com.modrinth.theseus", "profiles"),
            ],
        }

    def _get_linux_paths(self) -> Dict[str, List[str]]:
        """Get Linux launcher paths."""
        home = os.path.expanduser("~")

        return {
            "minecraft": [
                os.path.join(home, ".minecraft"),
            ],
            "prism_launcher": [
                os.path.join(home, ".local", "share", "PrismLauncher", "instances"),
            ],
            "multimc": [
                os.path.join(home, ".local", "share", "multimc", "instances"),
                os.path.join(home, "MultiMC", "instances"),
            ],
            "atlauncher": [
                os.path.join(home, ".local", "share", "ATLauncher", "instances"),
                os.path.join(home, "ATLauncher", "instances"),
            ],
            "ftb": [
                os.path.join(home, ".local", "share", "ftb", "instances"),
            ],
            "gdlauncher": [
                os.path.join(home, ".config", "gdlauncher_next", "instances"),
            ],
            "modrinth": [
                os.path.join(
                    home, ".local", "share", "com.modrinth.theseus", "profiles"
                ),
            ],
        }

    def _get_macos_paths(self) -> Dict[str, List[str]]:
        """Get macOS launcher paths."""
        home = os.path.expanduser("~")

        return {
            "minecraft": [
                os.path.join(home, "Library", "Application Support", "minecraft"),
            ],
            "prism_launcher": [
                os.path.join(
                    home, "Library", "Application Support", "PrismLauncher", "instances"
                ),
            ],
            "multimc": [
                os.path.join(
                    home, "Library", "Application Support", "multimc", "instances"
                ),
            ],
            "curseforge": [
                os.path.join(home, "curseforge", "minecraft", "Instances"),
            ],
            "atlauncher": [
                os.path.join(
                    home, "Library", "Application Support", "ATLauncher", "instances"
                ),
            ],
            "ftb": [
                os.path.join(
                    home, "Library", "Application Support", "ftb", "instances"
                ),
            ],
        }

    def discover_instances(self) -> List[MinecraftInstance]:
        """Discover all Minecraft instances from all launchers."""
        instances = []
        launcher_paths = self.get_launcher_paths()

        for launcher, paths in launcher_paths.items():
            for path in paths:
                instances.extend(self._scan_launcher_directory(launcher, path))

        return instances

    def discover_launchers(self) -> List[str]:
        """Discover all launchers that have instances."""
        launchers = []
        launcher_paths = self.get_launcher_paths()

        for launcher, paths in launcher_paths.items():
            for path in paths:
                if os.path.exists(path) and os.path.isdir(path):
                    launchers.append(launcher)
                    break

        return launchers

    def _scan_launcher_directory(
        self, launcher: str, base_path: str
    ) -> List[MinecraftInstance]:
        """Scan a launcher directory for instances."""
        instances = []

        if not os.path.exists(base_path):
            return instances

        try:
            if launcher == "minecraft":
                # For vanilla Minecraft, there's just one instance
                instance = self._scan_vanilla_instance(base_path)
                if instance:
                    instances.append(instance)
            else:
                # For other launchers, scan subdirectories
                for item in os.listdir(base_path):
                    item_path = os.path.join(base_path, item)
                    if os.path.isdir(item_path):
                        instance = self._scan_instance_directory(
                            launcher, item, item_path
                        )
                        if instance:
                            instances.append(instance)
        except (PermissionError, OSError):
            # Skip directories we can't access
            pass

        return instances

    def _scan_vanilla_instance(self, minecraft_dir: str) -> Optional[MinecraftInstance]:
        """Scan vanilla Minecraft directory."""
        if not os.path.exists(minecraft_dir):
            return None

        mods_dir = os.path.join(minecraft_dir, "mods")
        datapacks_dir = os.path.join(minecraft_dir, "saves")

        mods_count = 0
        if os.path.exists(mods_dir):
            try:
                mods_count = len(
                    [f for f in os.listdir(mods_dir) if f.endswith((".jar", ".zip"))]
                )
            except (PermissionError, OSError):
                pass

        return MinecraftInstance(
            name="Minecraft",
            path=minecraft_dir,
            launcher="minecraft",
            mods_count=mods_count,
        )

    def _scan_instance_directory(
        self, launcher: str, name: str, instance_path: str
    ) -> Optional[MinecraftInstance]:
        """Scan an individual instance directory."""
        # Look for minecraft directory or .minecraft directory
        minecraft_dirs = [
            os.path.join(instance_path, "minecraft"),
            os.path.join(instance_path, ".minecraft"),
            instance_path,  # Some launchers store everything in the root
        ]

        minecraft_dir = None
        for dir_path in minecraft_dirs:
            if os.path.exists(dir_path):
                minecraft_dir = dir_path
                break

        if not minecraft_dir:
            return None

        # Get instance information
        version = self._get_instance_version(launcher, instance_path, minecraft_dir)
        mod_loader = self._get_mod_loader(minecraft_dir)
        mods_count = self._count_mods(minecraft_dir)

        return MinecraftInstance(
            name=name,
            path=minecraft_dir,
            launcher=launcher,
            version=version,
            mod_loader=mod_loader,
            mods_count=mods_count,
        )

    def _get_instance_version(
        self, launcher: str, instance_path: str, minecraft_dir: str
    ) -> Optional[str]:
        """Try to determine the Minecraft version of an instance."""
        # Try to read from launcher-specific config files
        if launcher in ("prism_launcher", "multimc"):
            cfg_path = os.path.join(instance_path, "instance.cfg")
            if os.path.exists(cfg_path):
                try:
                    with open(cfg_path, "r") as f:
                        content = f.read()
                        match = re.search(r'^(?:IntendedVersion|ManagedPackVersionName)=(.+)$', content, re.MULTILINE)
                        if match:
                            return match.group(1).strip()
                except (PermissionError, OSError):
                    pass
        # I actually only used Prism and MultiMC
        # I did the CurseForge completion with AI, not sure if it's correct
        elif launcher == "curseforge":
            manifest_path = os.path.join(instance_path, "manifest.json")
            if os.path.exists(manifest_path):
                try:
                    with open(manifest_path, "r") as f:
                        manifest = json.load(f)
                        return manifest.get("minecraft", {}).get("version")
                except (PermissionError, OSError, json.JSONDecodeError):
                    pass

        return None

    def _get_mod_loader(self, minecraft_dir: str) -> Optional[str]:
        """Determine the mod loader type."""
        # Check for Forge
        if os.path.exists(os.path.join(minecraft_dir, "config")):
            # Forge usually creates a config directory
            mods_dir = os.path.join(minecraft_dir, "mods")
            if os.path.exists(mods_dir):
                try:
                    for mod_file in os.listdir(mods_dir):
                        if "forge" in mod_file.lower():
                            return "forge"
                        elif "fabric" in mod_file.lower():
                            return "fabric"
                        elif "quilt" in mod_file.lower():
                            return "quilt"
                except (PermissionError, OSError):
                    pass

        # Check for Fabric
        fabric_dir = os.path.join(minecraft_dir, "fabric-installer")
        if os.path.exists(fabric_dir):
            return "fabric"

        return None

    def _count_mods(self, minecraft_dir: str) -> int:
        """Count the number of mods in the instance."""
        mods_dir = os.path.join(minecraft_dir, "mods")
        if not os.path.exists(mods_dir):
            return 0

        try:
            return len(
                [f for f in os.listdir(mods_dir) if f.endswith((".jar", ".zip"))]
            )
        except (PermissionError, OSError):
            return 0


if __name__ == "__main__":
    discovery = InstanceDiscovery()
    launchers = discovery.discover_launchers()
    for launcher in launchers:
        print(f"Discovered launcher: {launcher}")
    instances = discovery.discover_instances()
    for instance in instances:
        print(instance)

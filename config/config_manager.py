"""
Configuration Manager for SNS Automation Toolkit
Handles secure loading and management of API keys and credentials.
"""

import json
import os
from pathlib import Path
from typing import Dict, Any, Optional


class ConfigManager:
    """Manages configuration and API credentials for SNS platforms."""

    DEFAULT_CONFIG_PATH = "config.json"

    TEMPLATE_CONFIG = {
        "x_twitter": {
            "api_key": "",
            "api_secret": "",
            "access_token": "",
            "access_token_secret": "",
            "bearer_token": ""
        },
        "threads": {
            "username": "",
            "password": ""
        },
        "linkedin": {
            "client_id": "",
            "client_secret": "",
            "access_token": ""
        },
        "facebook": {
            "access_token": "",
            "page_id": ""
        }
    }

    def __init__(self, config_path: Optional[str] = None):
        """
        Initialize ConfigManager.

        Args:
            config_path: Path to config.json file. Defaults to './config.json'
        """
        self.config_path = config_path or self.DEFAULT_CONFIG_PATH
        self.config: Dict[str, Any] = {}
        self._load_config()

    def _load_config(self) -> None:
        """Load configuration from file or create template if not exists."""
        if not os.path.exists(self.config_path):
            self._create_template()
            raise FileNotFoundError(
                f"Configuration file not found. A template has been created at '{self.config_path}'.\n"
                f"Please fill in your API credentials and try again.\n"
                f"IMPORTANT: Do not commit this file to version control!"
            )

        try:
            with open(self.config_path, 'r', encoding='utf-8') as f:
                self.config = json.load(f)
            self._validate_config()
        except json.JSONDecodeError as e:
            raise ValueError(f"Invalid JSON in config file: {e}")
        except Exception as e:
            raise RuntimeError(f"Error loading config file: {e}")

    def _create_template(self) -> None:
        """Create a template configuration file."""
        try:
            with open(self.config_path, 'w', encoding='utf-8') as f:
                json.dump(self.TEMPLATE_CONFIG, f, indent=2, ensure_ascii=False)
            print(f"Template configuration file created at: {self.config_path}")
        except Exception as e:
            raise RuntimeError(f"Error creating template config: {e}")

    def _validate_config(self) -> None:
        """Validate that config has required structure."""
        required_platforms = ["x_twitter", "threads", "linkedin", "facebook"]
        for platform in required_platforms:
            if platform not in self.config:
                raise ValueError(f"Missing required platform '{platform}' in config")

    def get_platform_config(self, platform: str) -> Dict[str, Any]:
        """
        Get configuration for a specific platform.

        Args:
            platform: Platform name (x_twitter, threads, linkedin, facebook)

        Returns:
            Dictionary containing platform credentials

        Raises:
            KeyError: If platform not found in config
        """
        platform = platform.lower()
        if platform not in self.config:
            raise KeyError(f"Platform '{platform}' not found in configuration")
        return self.config[platform]

    def get_credential(self, platform: str, key: str) -> str:
        """
        Get a specific credential for a platform.

        Args:
            platform: Platform name
            key: Credential key (e.g., 'api_key', 'access_token')

        Returns:
            Credential value

        Raises:
            KeyError: If platform or key not found
        """
        platform_config = self.get_platform_config(platform)
        if key not in platform_config:
            raise KeyError(f"Credential '{key}' not found for platform '{platform}'")
        return platform_config[key]

    def is_platform_configured(self, platform: str) -> bool:
        """
        Check if a platform has been configured (has non-empty credentials).

        Args:
            platform: Platform name

        Returns:
            True if platform has at least one non-empty credential
        """
        try:
            platform_config = self.get_platform_config(platform)
            return any(value.strip() for value in platform_config.values() if isinstance(value, str))
        except KeyError:
            return False

    def update_config(self, platform: str, credentials: Dict[str, str]) -> None:
        """
        Update configuration for a platform.

        Args:
            platform: Platform name
            credentials: Dictionary of credentials to update
        """
        if platform not in self.config:
            self.config[platform] = {}

        self.config[platform].update(credentials)
        self._save_config()

    def _save_config(self) -> None:
        """Save configuration to file."""
        try:
            with open(self.config_path, 'w', encoding='utf-8') as f:
                json.dump(self.config, f, indent=2, ensure_ascii=False)
        except Exception as e:
            raise RuntimeError(f"Error saving config file: {e}")

    def list_configured_platforms(self) -> list:
        """
        Get list of configured platforms.

        Returns:
            List of platform names that have been configured
        """
        return [
            platform for platform in self.config.keys()
            if self.is_platform_configured(platform)
        ]


def get_config(config_path: Optional[str] = None) -> ConfigManager:
    """
    Convenience function to get a ConfigManager instance.

    Args:
        config_path: Optional path to config file

    Returns:
        ConfigManager instance
    """
    return ConfigManager(config_path)


if __name__ == "__main__":
    # Test the config manager
    try:
        config = ConfigManager()
        print("Configuration loaded successfully!")
        print(f"Configured platforms: {config.list_configured_platforms()}")
    except FileNotFoundError as e:
        print(f"Setup required: {e}")
    except Exception as e:
        print(f"Error: {e}")

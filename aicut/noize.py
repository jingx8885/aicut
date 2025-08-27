from __future__ import annotations

import logging
from dataclasses import dataclass
from typing import Literal

from aicut.bgm import BgmProcessor

from .config import NoizeConfig

logger = logging.getLogger(__name__)


NoizeMode = Literal["truncate", "loop"]


@dataclass
class NoizeOptions:
    mode: NoizeMode = "loop"
    gain_db: float = -25.0


class NoizeProcessor(BgmProcessor):
    """白噪音处理器，负责白噪音的添加和混音"""
    
    def __init__(self, config: NoizeConfig):
        self.config = config


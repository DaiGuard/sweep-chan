"""Robot <-> Arm UART ASCII protocol (115200 bps, '$' prefix, '\\n' terminator)."""

from __future__ import annotations

import re
from dataclasses import dataclass
from enum import Enum

ARM_UART_BAUDRATE = 115200
ARM_THROW_POWER_MAX = 100
_ERR_CODE_RE = re.compile(r"^[A-Za-z0-9_]{1,31}$")


class ArmCommandType(str, Enum):
    GRAB = "GRAB"
    THROW = "THROW"
    HOME = "HOME"
    STATUS_QUERY = "STATUS?"


@dataclass(frozen=True)
class ArmCommand:
    type: ArmCommandType
    throw_power: int = 0


class ArmResponseType(str, Enum):
    ACK = "ACK"
    DONE_GRAB_SUCCESS = "DONE_GRAB_SUCCESS"
    DONE_GRAB_EMPTY = "DONE_GRAB_EMPTY"
    DONE_THROW_OK = "DONE_THROW_OK"
    ERROR = "ERROR"


@dataclass(frozen=True)
class ArmResponse:
    type: ArmResponseType
    error_code: str = ""


def format_arm_command(cmd: ArmCommand) -> str:
    if cmd.type == ArmCommandType.GRAB:
        return "$GRAB\n"
    if cmd.type == ArmCommandType.HOME:
        return "$HOME\n"
    if cmd.type == ArmCommandType.STATUS_QUERY:
        return "$STATUS?\n"
    if cmd.type == ArmCommandType.THROW:
        if not (0 <= cmd.throw_power <= ARM_THROW_POWER_MAX):
            raise ValueError(f"throw_power out of range: {cmd.throw_power}")
        return f"$THROW,{cmd.throw_power}\n"
    raise ValueError(f"Unsupported command type: {cmd.type}")


def parse_arm_command(frame: str) -> ArmCommand:
    if len(frame) < 2 or not frame.startswith("$") or not frame.endswith("\n"):
        raise ValueError(f"Invalid frame framing: {frame!r}")
    body = frame[1:-1]
    if body == "GRAB":
        return ArmCommand(ArmCommandType.GRAB)
    if body == "HOME":
        return ArmCommand(ArmCommandType.HOME)
    if body == "STATUS?":
        return ArmCommand(ArmCommandType.STATUS_QUERY)
    if body.startswith("THROW,"):
        power_str = body[len("THROW,") :]
        if not power_str.isdigit() or len(power_str) > 3:
            raise ValueError(f"Invalid throw power: {power_str!r}")
        power = int(power_str)
        if not (0 <= power <= ARM_THROW_POWER_MAX):
            raise ValueError(f"throw_power out of range: {power}")
        return ArmCommand(ArmCommandType.THROW, throw_power=power)
    raise ValueError(f"Unknown arm command: {frame!r}")


def format_arm_response(resp: ArmResponse) -> str:
    if resp.type == ArmResponseType.ACK:
        return "$ACK\n"
    if resp.type == ArmResponseType.DONE_GRAB_SUCCESS:
        return "$DONE,GRAB_SUCCESS\n"
    if resp.type == ArmResponseType.DONE_GRAB_EMPTY:
        return "$DONE,GRAB_EMPTY\n"
    if resp.type == ArmResponseType.DONE_THROW_OK:
        return "$DONE,THROW_OK\n"
    if resp.type == ArmResponseType.ERROR:
        if not _ERR_CODE_RE.match(resp.error_code):
            raise ValueError(f"Invalid error_code: {resp.error_code!r}")
        return f"$ERR,{resp.error_code}\n"
    raise ValueError(f"Unsupported response type: {resp.type}")


def parse_arm_response(frame: str) -> ArmResponse:
    if len(frame) < 2 or not frame.startswith("$") or not frame.endswith("\n"):
        raise ValueError(f"Invalid frame framing: {frame!r}")
    body = frame[1:-1]
    if body == "ACK":
        return ArmResponse(ArmResponseType.ACK)
    if body == "DONE,GRAB_SUCCESS":
        return ArmResponse(ArmResponseType.DONE_GRAB_SUCCESS)
    if body == "DONE,GRAB_EMPTY":
        return ArmResponse(ArmResponseType.DONE_GRAB_EMPTY)
    if body == "DONE,THROW_OK":
        return ArmResponse(ArmResponseType.DONE_THROW_OK)
    if body.startswith("ERR,"):
        code = body[len("ERR,") :]
        if not _ERR_CODE_RE.match(code):
            raise ValueError(f"Invalid error code: {code!r}")
        return ArmResponse(ArmResponseType.ERROR, error_code=code)
    raise ValueError(f"Unknown arm response: {frame!r}")

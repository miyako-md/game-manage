"""Verified QQ transport identity supplied only by a trusted bot ingress."""
from dataclasses import dataclass

@dataclass(frozen=True, slots=True)
class QqIdentity:
    """app_id names the bot: the official AppID, or ``onebot:<bot QQ number>``.

    group_openid / sender_openid are opaque strings: official openids, or for
    OneBot the group number and the sender's QQ number. Replies still mask long
    numbers (``safe_text``), so stored QQ numbers are never echoed to a group."""
    app_id: str
    scene: str
    group_openid: str | None
    sender_openid: str

    def __post_init__(self):
        for value in (self.app_id, self.sender_openid):
            if not isinstance(value,str) or not value.strip() or len(value)>256:
                raise ValueError('Invalid QQ identity')
        if self.scene not in {'group','c2c'}:
            raise ValueError('Invalid QQ scene')
        if self.scene=='group':
            if not isinstance(self.group_openid,str) or not self.group_openid.strip() or len(self.group_openid)>256:
                raise ValueError('Invalid QQ group')
        elif self.group_openid is not None:
            raise ValueError('C2C identity cannot contain a group')

@dataclass(frozen=True, slots=True)
class InboundMessage:
    identity: QqIdentity
    message_id: str
    content: str
    received_at: str
    reply_deadline: str

# Import all models so SQLAlchemy registers them before create_all
from app.models.user import User  # noqa: F401
from app.models.player import Player  # noqa: F401
from app.models.field_owner import FieldOwner  # noqa: F401
from app.models.team import Team, team_players  # noqa: F401
from app.models.team_invite import TeamInvite  # noqa: F401
from app.models.field import Field  # noqa: F401
from app.models.match_request import MatchRequest  # noqa: F401
from app.models.match import Match  # noqa: F401

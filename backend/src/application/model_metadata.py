# Add each individual models imports here

from application.core.models import AppSQLModel, MLSQLModel

from .features.admin.models import *
from .features.admin_auth.models import *
from .features.admin_console.models import *
from .features.auth.models import *
from .features.dev.models import *
from .features.landing.models import *
from .features.lookup.models import *
from .features.ml_data.models import *
from .features.ml_train.models import *
from .features.ml_worker.models import *
from .features.subscription.models import *
from .features.users.models import *

# Tracked by alembic migrations
app_metadata = AppSQLModel.metadata

# Not tracked, synced by `uv run migrate-ml`
ml_target_metadata = MLSQLModel.metadata

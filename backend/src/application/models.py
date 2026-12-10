# Add each individual models imports here

from application.core.models import AppSQLModel

from .features.admin.models import *
from .features.admin_auth.models import *
from .features.auth.models import *
from .features.ml_data.models import *
from .features.ml_train.models import *
from .features.ml_worker.models import *
from .features.users.models import *

target_metadata = AppSQLModel.metadata

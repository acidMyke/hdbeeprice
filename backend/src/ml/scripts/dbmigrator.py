from __future__ import annotations

from pydantic_settings import BaseSettings, SettingsConfigDict

from ml.database import prepare_ml_database


class MigratorSettings(BaseSettings):
    model_config = SettingsConfigDict(
        cli_parse_args=True,
        cli_implicit_flags=True,
        cli_kebab_case=True,
    )
    dry_run: bool = True


def main() -> int:
    args = MigratorSettings()
    prepare_ml_database(dry_run=args.dry_run)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

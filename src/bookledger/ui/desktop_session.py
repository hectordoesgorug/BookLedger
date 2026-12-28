"""Desktop library services, independent of the window toolkit."""

from __future__ import annotations

import logging
from logging.handlers import RotatingFileHandler
import os
from queue import SimpleQueue
import webbrowser

from bookledger.config_store import AppConfigStore
from bookledger.db.database import Database
from bookledger.paths import AppPaths
from bookledger.provider_registry import build_providers
from bookledger.provider_settings import ProviderSettings, ProviderSettingsStore
from bookledger.services.activity_log import log_activity
from bookledger.services.backups import BackupService
from bookledger.services.catalog import CatalogService
from bookledger.services.currency import (
    CurrencyService,
    ExchangeRateService,
    format_money,
)
from bookledger.services.lifecycle import CopyLifecycleService
from bookledger.services.metadata import MetadataLookupService
from bookledger.services.mobile_activity import MobileActivityStore
from bookledger.services.mobile_connection import MobileConnectionService
from bookledger.services.mobile_incoming import MobileIncomingStore
from bookledger.services.photos import PhotoService
from bookledger.services.posters import PosterService
from bookledger.services.reports import ReportService
from bookledger.services.updates import REPOSITORY_URL
from bookledger.services.verification import VerificationService
from bookledger.ui.desktop_presentation import resolve_accent


class DesktopSession:
    """Initialize the same portable data and services for a Dear PyGui window."""

    def __init__(self, paths: AppPaths, *, isolated=False):
        self.paths = paths
        self.isolated = isolated
        self.mobile_enabled = not isolated
        paths.prepare()
        self.db = Database(paths.database)
        paths.migrate_legacy_photos(self.db)
        if (paths.legacy_data / "bookledger.sqlite3").exists():
            report = VerificationService(self.db, paths.data).verify()
            if not report.ok:
                raise RuntimeError(
                    "Portable migration verification failed; legacy data was preserved.\n"
                    + report.message
                )
            paths.finalize_legacy_migration()
        fallback = None if isolated else paths.provider_config_fallback()
        self.config_store = AppConfigStore(paths.provider_config, fallback)
        self.mobile_incoming_store = MobileIncomingStore(self.db, paths.data)
        self.mobile_incoming_store.recover()
        self._configuration_warnings = self.config_store.migrate_legacy_settings(
            self.db,
            paths.google_books_config,
            None if isolated else paths._profile_google_books_config(),
        )
        defaults = ProviderSettings.defaults().to_document(
            {
                "api_keys": {"google_books": ""},
                "logging": {"enabled": False},
                "preferences": {
                    "theme": "bootstrap-light",
                    "accent": "Teal",
                    "currency": "PHP",
                },
            }
        )
        self._configuration_warnings += self.config_store.ensure_defaults(defaults)
        self.currency_service = CurrencyService(
            self.db, ExchangeRateService(self.db), None, self.config_store
        )
        self.currency = self.currency_service.reconcile()
        self._active_theme = (
            "bootstrap-dark"
            if self.config_store.get(("preferences", "theme")) == "bootstrap-dark"
            else "bootstrap-light"
        )
        self._accent_name = resolve_accent(
            self.config_store.get(("preferences", "accent"), "Teal")
        )
        self.provider_settings_store = ProviderSettingsStore(
            paths.provider_config,
            fallback or paths.root / ".isolated-profile" / "config.json",
            config_store=self.config_store,
        )
        self.provider_settings = self.provider_settings_store.load()
        if self._configuration_warnings and not self.provider_settings_store.warning:
            self.provider_settings_store.warning = " ".join(
                self._configuration_warnings
            )
        self.catalog = CatalogService(
            self.db, paths.data, config_store=self.config_store
        )
        self.reports = ReportService(self.db)
        self.photos = PhotoService(paths.photos, paths.trash)
        self.lifecycle = CopyLifecycleService(self.db, paths.data)
        self.verifier = VerificationService(self.db, paths.data)
        self.backups = BackupService(
            self.db, paths.data, paths.backups, paths.provider_config
        )
        self.currency_service.backup = self.backups
        self.posters = PosterService(self.db, paths, currency=lambda: self.currency)
        self.refresh_metadata()
        self.mobile_activity_store = MobileActivityStore(self.db)
        self.mobile_events = SimpleQueue()
        self.mobile_connection_service = MobileConnectionService(
            self.config_store,
            incoming_store=self.mobile_incoming_store,
            on_reception_change=lambda active: self.mobile_events.put(
                ("reception", active)
            ),
            on_batch_ready=lambda batch: self.mobile_events.put(("batch", batch)),
            on_activity=self._record_mobile_activity,
            on_state_change=lambda: self.mobile_events.put(("state", None)),
        )
        self._optional_logger = logging.getLogger("bookledger.optional_diagnostics")
        self._logging_enabled = bool(
            self.config_store.get(("logging", "enabled"), False)
        )
        self._logging_warning = self.configure_logging(self._logging_enabled)
        self._log_event("application_started")

    def _load_api_credentials(self):
        credentials = {}
        for key in ("google_books", "bigbook", "hardcover"):
            try:
                value = self.config_store.get(("api_keys", key), "")
            except (OSError, ValueError):
                value = ""
            credentials[key] = value if isinstance(value, str) else ""
        return credentials

    def refresh_metadata(self):
        self.metadata_lookup = MetadataLookupService(
            build_providers(
                self.provider_settings, credentials=self._load_api_credentials()
            )
        )

    def money(self, minor):
        return format_money(minor, self.currency)

    def _open_github(self):
        webbrowser.open(REPOSITORY_URL)

    def _open_path(self, path):
        os.startfile(str(path))

    def _open_poster_folder(self):
        self._open_path(self.paths.posters)

    def _record_mobile_activity(self, event):
        try:
            self.mobile_activity_store.record(event)
        except Exception:
            self._log_event("mobile_activity_failed")
        finally:
            self.mobile_events.put(("activity", None))

    def configure_logging(self, enabled):
        logger = self._optional_logger
        for handler in tuple(logger.handlers):
            logger.removeHandler(handler)
            handler.close()
        logger.setLevel(logging.INFO)
        logger.propagate = False
        if not enabled:
            return ""
        try:
            handler = RotatingFileHandler(
                self.paths.log_file, maxBytes=1_000_000, backupCount=5, encoding="utf-8"
            )
            handler.setFormatter(
                logging.Formatter("%(asctime)s %(levelname)s %(message)s")
            )
            logger.addHandler(handler)
        except OSError as exc:
            return f"Could not open the activity log: {exc}"
        return ""

    def _log_event(self, event, **details):
        if self._logging_enabled:
            try:
                log_activity(self._optional_logger, event, **details)
            except Exception:
                pass

    def _sale_history_text(self, history):
        if not history:
            return "No sale transactions recorded."
        lines = []
        for number, sale in enumerate(history, start=1):
            status = "Voided" if sale.get("voided_at") else "Completed"
            lines.extend(
                (
                    f"Sale {number} - {status}",
                    f"Transaction ID: {sale['sale_id']}",
                    f"Date Sold: {sale['sale_date']}",
                    f"Original Price: {self.money(sale['price_minor'])}",
                )
            )
            if sale.get("voided_at"):
                lines.extend(
                    (
                        f"Sale Voided: {sale['voided_at']}",
                        f"Reason: {sale.get('void_reason') or 'Not recorded'}",
                    )
                )
            lines.append("")
        return "\n".join(lines)

    def close(self):
        self.mobile_connection_service.stop()
        self._log_event("application_closed")
        self.configure_logging(False)

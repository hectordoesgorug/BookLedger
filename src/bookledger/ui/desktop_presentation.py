"""Toolkit-independent desktop labels, palette and ordering rules."""

from datetime import date

NAVIGATION_ITEMS = (
    ("Dashboard", "icon-dashboard.svg", "⌂"),
    ("Catalog", "icon-catalog.svg", "▤"),
    ("Inventory", "icon-inventory.svg", "▦"),
    ("Acquisitions", "icon-acquisitions.svg", "+"),
    ("Sale History", "icon-sale history.svg", "↗"),
    ("Reports", "icon-reports.svg", "▥"),
    ("Settings", "icon-settings.svg", "⚙"),
    ("About", "icon-help.svg", "?"),
    ("Update", "icon-update.svg", "↻"),
)

NAVIGATION_TOOLTIPS = {
    "Dashboard": "View inventory totals and recently added copies.",
    "Catalog": "Browse copy cards, search, filter and sort your library.",
    "Inventory": "View and sort physical copy details in a table.",
    "Acquisitions": "Add a book and its physical copy to the library.",
    "Sale History": "Review recorded sales and reversals.",
    "Reports": "Review inventory and sales summaries.",
    "Settings": "Configure mobile pairing, metadata, storage and preferences.",
    "About": "Read the BookLedger user guide.",
    "Update": "Check for stable BookLedger releases.",
}

ABOUT_GUIDE_PAGES = (
    (
        "Dashboard",
        "About BookLedger",
        (
            (
                "p",
                None,
                "BookLedger is an offline-first desktop library for organizing books and the individual physical copies you own or sell. The desktop library is the authoritative record; the mobile companion sends captures to it.",
            ),
            (
                "bullet",
                "Bibliographic record",
                "describes a title or edition and can be shared by several copies.",
            ),
            (
                "bullet",
                "Physical copy",
                "has its own Copy ID, photograph, format, condition, location, price, and inventory status.",
            ),
            (
                "note",
                "Offline use",
                "Cataloging, inventory, sales, and reports use the local database. ISBN metadata lookup needs an internet connection when you request it.",
            ),
        ),
    ),
    (
        "Acquisitions",
        "Adding books",
        (
            (
                "p",
                None,
                "You can enter book details yourself or use an ISBN lookup to suggest metadata. Check every suggested value before saving; provider records can be incomplete or describe a different edition.",
            ),
            (
                "steps",
                None,
                (
                    (
                        "Open the form.",
                        "Choose Acquisitions and Add a book, Catalog and Add Book, or Dashboard and Add a book.",
                    ),
                    (
                        "Enter the book details.",
                        "Title, Author, and Genre are required. ISBN, publisher, year, edition, page count, SRP, and synopsis are optional.",
                    ),
                    (
                        "Enter copy details.",
                        "Format, Condition, Location, Price in the selected currency, and a readable Copy Photo are required. Choose Photo to select the image. Location starts at Not Specified.",
                    ),
                    (
                        "Review and save.",
                        "Correct any red field message, then choose Save Book. Your entered details remain in the form if validation fails.",
                    ),
                ),
            ),
            (
                "bullet",
                "ISBN lookup",
                "Enter an ISBN and choose Look Up ISBN. Returned metadata fills empty fields and leaves your existing entries in place. Lookup is optional; manual entry is supported.",
            ),
        ),
    ),
    (
        "Catalog",
        "Catalog and Inventory",
        (
            (
                "p",
                None,
                "Catalog presents one photo card for each active physical copy. Inventory presents the same copies in a sortable table.",
            ),
            (
                "bullet",
                "Find copies",
                "Use the search box and Genre, Condition, Location, and Status filters. Catalog sorts by Title, Copy ID, Price, Genre, Condition, Location, or Status; use the adjacent arrow to switch between ascending and descending order. Inventory sorts by its column headings.",
            ),
            (
                "bullet",
                "Edit a copy",
                "Double-click a row in Inventory, or choose Edit Book from a copy's Catalog context menu. Changes apply to that physical copy.",
            ),
            (
                "bullet",
                "Separate copies",
                "Adding another copy of the same ISBN reuses its bibliographic record after confirmation. A different ISBN remains a separate record, even when title and author match.",
            ),
            (
                "note",
                "Copy status",
                "Available, Listed, Not for Sale, and Sold belong to individual copies. Sold copies remain in inventory and history.",
            ),
        ),
    ),
    (
        "Sale History",
        "Sales and reports",
        (
            (
                "steps",
                None,
                (
                    (
                        "Select a copy.",
                        "In Catalog or Inventory, open its context menu.",
                    ),
                    (
                        "Record a sale.",
                        "Choose Mark as Sold. BookLedger records the current Price and today's local date.",
                    ),
                    (
                        "Reverse a sale.",
                        "Change a Sold copy to another status and choose a reason. The original sale remains in Sale History as a reversed event.",
                    ),
                ),
            ),
            (
                "bullet",
                "Sale History",
                "Lists completed and reversed sale events. Reversed sales remain visible but are excluded from sales revenue.",
            ),
            (
                "bullet",
                "Reports",
                "Inventory Summary counts active copies and titles. Inventory Valuation uses copy prices; Expected Revenue includes Available and Listed copies; Sales Revenue uses completed sale events.",
            ),
            (
                "bullet",
                "Dashboard",
                "Shows copy and title counts by status and recently added copies.",
            ),
        ),
    ),
    (
        "Settings",
        "Settings and customization",
        (
            (
                "p",
                None,
                "Open Settings and choose Preferences to customize lists and appearance. Changes to a configured value affect the choices available for future edits.",
            ),
            (
                "bullet",
                "Genre and Format",
                "Add or rename values in Preferences. A value assigned to copies cannot be deleted; update those copies or rename the value to move the assignments.",
            ),
            (
                "bullet",
                "Location",
                "Not Specified is a fixed system default and cannot be renamed or removed. Add and rename other locations in Preferences. A location assigned to a copy cannot be deleted.",
            ),
            (
                "bullet",
                "Shop logo",
                "Change Logo selects the configurable shop image, and Add Logo Link sets its click-through address. Clear Logo removes that customization.",
            ),
            (
                "note",
                "Application branding",
                "The BookLedger banner and application identity are part of the app. They are separate from the configurable shop logo.",
            ),
            (
                "bullet",
                "Appearance and accent",
                "Choose Light or Dark and one of five accent colors in Preferences. Changes apply immediately and are saved for the next launch.",
            ),
        ),
    ),
    (
        "Settings",
        "Metadata and ISBN lookup",
        (
            (
                "p",
                None,
                "ISBN lookup queries the enabled providers in the order shown in Settings, Metadata Sources. Later providers can fill supported fields that earlier results left empty. Your manually entered values are preserved.",
            ),
            (
                "bullet",
                "Open Library",
                "Can return title, author, genre, publisher, publication year, edition, and page count.",
            ),
            (
                "bullet",
                "Google Books",
                "Can return title, author, genre, synopsis, publisher, publication year, and page count.",
            ),
            (
                "bullet",
                "Archive.org",
                "Can return title, author, synopsis, publisher, publication year, and edition.",
            ),
            (
                "bullet",
                "Booktopia",
                "Can return title, author, synopsis, publisher, publication year, edition, page count, and format.",
            ),
            (
                "bullet",
                "Bigbook",
                "Can return title, author, verified ISBN, synopsis, publication year, and page count.",
            ),
            (
                "bullet",
                "Hardcover",
                "Can return title, author, verified ISBN, genre, synopsis, publisher, publication year, edition, and page count.",
            ),
            (
                "note",
                "Provider order",
                "The default order is Open Library, Google Books, Archive.org, Hardcover, Booktopia, then Bigbook. Hardcover is enabled by default and requires a token in API Management; without one, lookup continues to the next provider. Bigbook starts disabled. Saved provider preferences are preserved.",
            ),
            (
                "bullet",
                "API Management",
                "Use Settings, API Management to show or hide, test, save, or remove credentials. Open Library, Archive.org, and Booktopia do not ask for a BookLedger API credential. Google Books accepts an optional key. Bigbook needs an API key and starts disabled. Hardcover is enabled by default and needs a personal token; missing credentials do not block later providers.",
            ),
            (
                "bullet",
                "Check a provider",
                "In Settings, use ISBN Lookup Test to select a provider, enter an ISBN, and inspect its result and field statuses. This tests that provider directly; it does not save a book.",
            ),
            (
                "bullet",
                "Review results",
                "Retrieved fields are suggestions. Confirm title, author, edition, and ISBN before saving. Unconfirmed ISBN results are not treated as verified matches.",
            ),
            (
                "note",
                "ISBN checks",
                "BookLedger checks ISBN-10 and ISBN-13 check digits. An invalid ISBN requires an explicit manual-entry override before saving.",
            ),
            (
                "warning",
                "Lookup problems",
                "No matching record or no data means the provider supplied no usable fields. Lookup failed can indicate a network, provider, credential, quota, or rate-limit problem. Check the ISBN and provider settings, try another enabled provider, or enter the details manually.",
            ),
        ),
    ),
    (
        "Settings",
        "Backup and restore",
        (
            (
                "p",
                None,
                "Backups are portable ZIP snapshots. They contain the database, managed copy and Trash photos, managed assets and posters, and application configuration. Activity logs, caches, and unrelated files are not included.",
            ),
            (
                "steps",
                None,
                (
                    (
                        "Create a backup.",
                        "Open Settings, Storage and Backup, then choose Back Up Now. Keep the resulting ZIP in a safe location.",
                    ),
                    (
                        "Restore a backup.",
                        "Choose Restore Backup, select the ZIP, review the confirmation, and confirm only if you intend to replace the active library.",
                    ),
                ),
            ),
            (
                "warning",
                "Restore replaces data",
                "BookLedger verifies the archive and creates a recovery backup before activation. Restore replaces the active database, photos, assets, and configuration; it does not merge libraries.",
            ),
            (
                "note",
                "Backup safety",
                "Archives are not encrypted and can contain configuration secrets. Protect backup files and keep one until you have confirmed the restored library.",
            ),
        ),
    ),
    (
        "About",
        "Statuses and messages",
        (
            (
                "bullet",
                "Inventory",
                "Available can be sold; Listed is listed for sale; Not for Sale is withheld from sale; Sold records a sale for that copy.",
            ),
            (
                "bullet",
                "Metadata",
                "The form can show Metadata retrieved, Partially retrieved, No matching ISBN record, Results returned but ISBN could not be confirmed, Record found but no usable supported metadata, or Metadata unavailable. Provider and field details explain which values were found.",
            ),
            (
                "bullet",
                "Mobile companion",
                "Not Paired means no device is registered. Paired - Connected means the paired phone confirmed its connection recently. Paired - Not Connected means no current confirmation is available. Receiving appears during an active transfer.",
            ),
            (
                "bullet",
                "Validation",
                "Required book fields are Title, Author, Genre, Format, Condition, Price, and Copy Photo. Red inline messages identify missing details, invalid configured values, or an invalid price. ISBN check-digit warnings can be overridden for manual entry; photo messages ask for a readable image.",
            ),
            (
                "note",
                "Colors vary by area",
                "Inventory uses green for Available, red for Sold, and neutral gray for Listed or Not for Sale. The mobile indicator uses green for Paired - Connected, amber for Paired - Not Connected and Receiving, red for a desktop service error, and gray for Not Paired. In ISBN Lookup Test, green OK means a field was returned; gray means No Data, N/A, or not checked. Its response time is green at 3 seconds or less and red when slower. Other status messages use green for success and red for errors; amber is used for a warning such as Receiving.",
            ),
        ),
    ),
    (
        "About",
        "Mobile companion",
        (
            (
                "p",
                None,
                "The Android companion captures ISBNs and cover photographs, then transfers those captures over your local network to BookLedger Desktop. It does not edit the library or replace desktop cataloging. Pair only on a trusted network because connection traffic uses unencrypted HTTP.",
            ),
            (
                "steps",
                None,
                (
                    (
                        "Pair the phone.",
                        "Open Settings and Mobile App Setup on the desktop. Scan its QR code, or enter the desktop's local IPv4 address, port, and temporary pairing code in Pair / Connect on Android.",
                    ),
                    (
                        "Capture one book.",
                        "Choose Single Entry. Scan a barcode, enter an ISBN manually, or choose No ISBN. Save the identifier, photograph the front cover, and choose Save. Use Retake if the photo needs replacing.",
                    ),
                    (
                        "Send the capture.",
                        "When the capture is ready and the phone is connected, choose Send. A failed transfer leaves the capture on the phone so you can reconnect and retry.",
                    ),
                    (
                        "Capture a batch.",
                        "Choose Bulk Entry and set a queue size from 5 to 20. Identify and photograph each book, then choose Queue. The queue can be sent when full; hold Queue to finish a smaller batch early, then choose Send.",
                    ),
                ),
            ),
            (
                "bullet",
                "Desktop cataloging",
                "After receipt, BookLedger opens one Add Book form at a time in the batch sequence. Review the ISBN and staged photo, complete required catalog and copy details, and save each book before the next capture opens. You can discard the current capture or cancel its form; other captures remain queued.",
            ),
            (
                "bullet",
                "Transfer recovery",
                "An incomplete transfer retains unacknowledged captures on the phone for retry. The desktop stages received batches and resumes cataloging after a restart. If desktop photo recovery is reported, use Settings, Storage and Backup, Retry Recovery, then restart BookLedger.",
            ),
            (
                "bullet",
                "Connection states",
                "Android shows Not paired, Pairing, Connecting, Connected, Disconnected, Desktop unavailable, Pairing rejected, Pairing no longer valid, or Connection error. The desktop indicator shows Not Paired, Paired - Connected, or Paired - Not Connected. Connected requires an authenticated confirmation within the last 45 seconds; Receiving marks an active incoming transfer. Mobile App Setup separately shows Starting local service, Ready for pairing, Service error, Stopping, or Service inactive.",
            ),
            (
                "warning",
                "If pairing or sending fails",
                "Confirm BookLedger Desktop is open and Mobile App Setup says Ready for pairing or Paired, both devices can reach each other on the same trusted local network, and the temporary pairing code has not expired. Try QR pairing or enter the desktop's private IPv4 address and port manually. Check that the local firewall permits BookLedger on the trusted network. If already paired, choose Reconnect now; if pairing was revoked, pair again. Keep Android open until receipt is confirmed; bulk captures are held in a session queue.",
            ),
            (
                "note",
                "Capture limits",
                "Single and bulk captures contain an optional ISBN and a front-cover photo. The Android companion is a capture and transfer tool; book details, copy condition, location, price, and final saving are handled in the desktop form.",
            ),
        ),
    ),
    (
        "About",
        "Data and moving between computers",
        (
            (
                "p",
                None,
                "The local SQLite database is the source of truth for bibliographic records, copies, status, and sales. Managed copy photographs, Trash photographs, and assets are stored with BookLedger's local data.",
            ),
            (
                "bullet",
                "Configuration",
                "Application preferences, provider order, and API credentials are stored in the BookLedger configuration. Protect the configuration and backups that contain credentials.",
            ),
            (
                "steps",
                None,
                (
                    (
                        "Back up the current computer.",
                        "Choose Back Up Now and copy the resulting BookLedger ZIP to a USB drive or other portable storage.",
                    ),
                    (
                        "Restore on the other computer.",
                        "Open Settings, Storage and Backup, select Restore Backup, choose that ZIP, and confirm replacement.",
                    ),
                    (
                        "Move work back later.",
                        "Create a new backup on the computer currently in use, then restore that newer ZIP on the original computer.",
                    ),
                ),
            ),
            (
                "warning",
                "No library merge",
                "Restore replaces the destination computer's active library. It does not combine edits from two computers. Keep the backups until you have checked the restored library.",
            ),
        ),
    ),
)

ACCENTS = {
    # Button fill, readable Light heading, readable Dark heading, pressed fill.
    "Teal": ("#087F7B", "#00736f", "#68ded1", "#005f5b"),
    "Blue": ("#2563C9", "#2056b4", "#97bfff", "#17458e"),
    "Purple": ("#794FC2", "#6941b0", "#c7aeff", "#54358c"),
    "Amber": ("#A36B05", "#866000", "#f1c56b", "#785005"),
    "Rose": ("#BE416C", "#ac325b", "#ffa6c3", "#8d2b4c"),
}


def resolve_accent(value):
    return value if isinstance(value, str) and value in ACCENTS else "Teal"


def _sold_last_sort(rows, key, reverse=False):
    in_stock = [row for row in rows if row["status"] != "Sold"]
    sold = [row for row in rows if row["status"] == "Sold"]
    return sorted(in_stock, key=key, reverse=reverse) + sorted(
        sold, key=key, reverse=reverse
    )


def _catalog_sort_rows(rows, field="Title", descending=False):
    key = {
        "Title": lambda row: row["title"].casefold(),
        "Copy ID": lambda row: int(row["copy_id"]),
        "Price": lambda row: int(row["display_price_minor"]),
        **{
            name.title(): lambda row, field=name: str(row.get(field) or "").casefold()
            for name in ("genre", "condition", "location", "status")
        },
    }.get(field, lambda row: row["title"].casefold())
    return sorted(
        rows,
        key=lambda row: (key(row), int(row["copy_id"])),
        reverse=descending,
    )


def _default_sales_order(rows):
    return sorted(rows, key=lambda row: (int(row["copy_id"]), int(row["sale_id"])))


def _sales_sort_key(column, row):
    if column == "code":
        return str(row["copy_code"]).casefold()
    if column == "title":
        return str(row["title"]).casefold()
    if column == "author":
        return str(row["author"]).casefold()
    if column == "sale_date":
        return str(row["sale_date"])
    if column == "sale_price":
        return int(row["price_minor"])
    raise KeyError(column)


def _month_shift(value: date, amount: int) -> date:
    month_index = value.year * 12 + value.month - 1 + amount
    return date(month_index // 12, month_index % 12 + 1, 1)

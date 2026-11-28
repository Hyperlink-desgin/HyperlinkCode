# Asset Management Application — Codebase & UI Guide

> **Source reviewed:** `asset.zip`  
> **Project type:** Django web application (Python)  
> **Main Django app:** `catalog`  
> **Purpose inferred from the source:** Maintain an organization's device/IT asset inventory, customer assignments, inventory views, and transfer/movement records.

This guide is based on the files present in the uploaded ZIP. UI descriptions are derived from the Django templates and CSS/JavaScript included in the project; the application was not launched in a browser, so these are source-based UI walkthroughs rather than screenshots of a running instance.

---

## 1. What the application does

The application is an **IT Asset Management system**. It provides authenticated users with a central place to:

- View a dashboard containing inventory counts.
- Browse devices and their hardware, configuration, status, and assignment.
- Add and edit device records.
- Import and export device data using spreadsheet formats.
- Search the device catalog.
- View customers and the devices assigned to them.
- View inventory and inventory labels.
- Track transfers such as deployment, stock movement, refresh, and stolen-device records.
- Scan a device QR/link and view a read-only asset summary.

The main business objects in the code are devices, customers, hardware models/configurations, locations, departments, inventory records, and transfer records.

## 2. Technology and architecture

| Area | What the source shows |
|---|---|
| Backend | Python with Django |
| UI rendering | Django server-rendered HTML templates |
| Styling/layout | Bootstrap 4 assets bundled under `catalog/static` |
| Tables | jQuery DataTables assets |
| Forms | Django forms and `django-bootstrap4` template tags |
| Spreadsheet import/export | `tablib` and `django-import-export` components |
| Authentication | Django authentication; most application views require login |
| Data layer | Django ORM models and migrations |
| QR/public scan | Django signing tokens used to build and validate public scan links |

### High-level request flow

```text
Browser
  |
  | HTTP request
  v
Django URL routing
  |
  v
catalog/urls.py
  |
  v
catalog/views.py
  |              \
  |               \ Django ORM queries
  v                v
Django templates  Database
  |
  v
HTML + Bootstrap + JavaScript
  |
  v
Browser UI
```

The project-level URL configuration in `asset/urls.py` (inside the `asset` Django package) connects the catalog application and Django's authentication/admin routes. The app-specific route names are declared in `catalog/urls.py`.

## 3. Repository / folder structure

The ZIP contains Git metadata (`.git`) and Python bytecode cache folders as well as the application. Those are repository/runtime artifacts, not part of the normal application flow.

```text
asset/
├── manage.py
├── README.md
├── asset/
│   ├── settings.py       # Django configuration
│   ├── urls.py           # Project-level URL routing
│   ├── asgi.py
│   └── wsgi.py
└── catalog/
    ├── admin.py          # Django admin registration/configuration
    ├── apps.py
    ├── forms.py          # Device quick-add form
    ├── models.py         # Database entities and relationships
    ├── resources.py      # Spreadsheet import/export definitions
    ├── signals.py        # Model/event signal handlers
    ├── urls.py           # Catalog routes
    ├── views.py          # Page and action logic
    ├── migrations/       # Database schema migrations
    ├── templates/
    │   ├── base_generic.html
    │   ├── index1.html
    │   ├── login.html
    │   ├── search_result.html
    │   └── catalog/
    │       ├── device_list.html
    │       ├── device_detail.html
    │       ├── device_edit.html
    │       ├── device_scan.html
    │       ├── device_scan_public.html
    │       ├── customer_list.html
    │       ├── customer_detail.html
    │       ├── tracker_list.html
    │       ├── tracker_detail.html
    │       └── ...
    └── static/
        ├── css/
        ├── js/
        ├── dt/           # DataTables CSS/JS
        └── logo.jpg
```

### Important files

- **`manage.py`** — command-line entry point for Django management tasks.
- **`asset/settings.py`** — installed apps, templates, database, timezone, static files, authentication and environment configuration.
- **`asset/urls.py`** — project-level route wiring.
- **`catalog/models.py`** — defines the business data stored in the database.
- **`catalog/views.py`** — receives requests, queries/saves data, and selects templates or file responses.
- **`catalog/forms.py`** — defines the device quick-add form and its field behavior.
- **`catalog/resources.py`** — controls device spreadsheet fields and import/export behavior.
- **`catalog/templates/base_generic.html`** — shared application shell, sidebar, responsive navigation and content layout.
- **`catalog/templates/`** — HTML for each screen.
- **`catalog/static/`** — Bootstrap, DataTables, custom styles, JavaScript and logo assets.
- **`catalog/migrations/`** — database schema history.

The ZIP does not contain a `requirements.txt` file at its root or in the inspected file list. The exact installable dependency versions therefore cannot be established from this upload alone.

## 4. Data model — what the database represents

The models in `catalog/models.py` are:

| Model | Role |
|---|---|
| `Device` | Main IT asset record: hostname, serial, customer, model, configuration, status, type, tag, location, notes, software and warranty |
| `Customer` | Person/customer record, linked to a department and location |
| `Model` | Hardware model catalogue |
| `DeviceConfiguration` | Hardware specification such as RAM, storage, generation and CPU cores |
| `Type` | Device category/type |
| `Location` | Location reference data |
| `Department` | Department reference data |
| `Tracker` | Transfer/movement document, including reason, departments/customers and linked equipment |
| `Inventory` | Inventory-related record used by inventory views |
| `Archive` | Archive-style copy of device information |

### Device fields and statuses

A device contains, among other fields:

- Hostname (required)
- Serial number
- Customer assignment
- Hardware model and configuration
- Device type
- Asset tag
- Location
- Notes and installed software
- Warranty end date
- Created/modified timestamps

The `Device` model defines these status values:

| Stored value | Display label |
|---|---|
| `0` | Received |
| `1` | Deployed |
| `2` | Inactive |
| `3` | In Stock |
| `4` | Decommission |
| `5` | Disposed |

The substatus values are:

| Stored value | Display label |
|---|---|
| `0` | Completed Shipment |
| `1` | Functional |
| `2` | Not In use |
| `3` | In Inventory |
| `4` | Decommissioned |
| `5` | Disposed |

The model helper methods `status_verbose()` and `substatus_verbose()` convert stored codes into display labels.

### Main relationships

- A device can be assigned to a customer; deleting a customer sets the device's customer reference to null.
- A device references a hardware model, optional configuration, type and location.
- A customer references a department and location.
- A tracker can refer to equipment and customer/departments involved in a movement.
- A device detail page shows tracker records in which the device is linked as either equipment field.

These relationships are implemented with Django model fields, primarily `ForeignKey` relationships.

## 5. UI look and feel

### Shared application layout

Most authenticated pages extend `base_generic.html`. This template provides the common application frame:

- A left-side navigation sidebar.
- An Asset brand/title area.
- Main content area to the right.
- A top/header area with a sidebar toggle.
- Responsive behavior for smaller screens.
- Bootstrap-based cards, buttons, forms and tables.
- A logout action at the bottom of the sidebar.

The sidebar navigation contains:

1. Dashboard
2. Devices
3. Customers
4. Inventory
5. Tracking
6. Admin

On desktop, the sidebar is designed to start in a compact state and expand when hovered. On smaller screens, a toggle opens the sidebar and a backdrop can be used to close it. The base template contains the JavaScript for these interactions.

**Visual impression from the source:** a conventional administrative dashboard: light page background, white card surfaces, dark/blue Bootstrap-style action buttons, compact navigation, and data-heavy tables. Exact rendered colors and spacing depend on the CSS rules in the base template and Bootstrap assets.

### Screen 1 — Dashboard

**Template:** `catalog/templates/index1.html`  
**View:** `index()` in `catalog/views.py`  
**Route name:** `catalog:index1` (application root)

The dashboard presents four summary cards:

- Devices
- Customers
- Deployed
- In stock

Below these cards is a breakdown table with device totals for:

- Total devices
- Laptop
- Desktop
- Monitor
- New

It also displays a visit count held in the user's Django session and includes a **View devices** button.

The counts are calculated in the `index()` view using Django ORM queries. Laptop/notebook, desktop/all-in-one, and monitor categories are derived from the related device type text. Deployed, in-stock and new counts use the device status codes.

**Conceptual layout:**

```text
┌──────────────┬─────────────────────────────────────────────┐
│ Sidebar      │ Dashboard                    [View devices] │
│              │                                             │
│ Dashboard    │ [Devices] [Customers] [Deployed] [In stock] │
│ Devices      │                                             │
│ Customers    │ Breakdown                                   │
│ Inventory    │ ┌────────┬───────┬────────┬────────┬───────┐ │
│ Tracking     │ │Category│ Total │ Laptop │Desktop │ ...   │ │
│ Admin        │ └────────┴───────┴────────┴────────┴───────┘ │
│              │ Visits: ...                                 │
│ Logout       │                                             │
└──────────────┴─────────────────────────────────────────────┘
```

### Screen 2 — Devices list

**Template:** `catalog/templates/catalog/device_list.html`  
**View:** `DeviceListView`  
**Route:** `/devices/`

This is the main asset catalogue. It displays a table with:

- Hostname
- Customer
- Model
- Configuration
- Serial number
- Asset tag
- Status
- Substatus
- Edit action

The page also provides:

- A search field for hostname, tag, serial, etc.
- **Manage in admin** for staff users.
- **Export** action.
- **Import** action.
- **Add asset** action.
- DataTables table behavior (sorting, paging and table controls).

The Add asset action opens a Bootstrap modal. Its form includes hostname, model, configuration, type, serial number, tag, customer, location, status, substatus, software and notes. The form posts to the device list endpoint. On valid submission, the view saves the record, displays a success message and redirects back to the device list. Invalid form data is returned to the page with validation errors.

The export/import actions are wired to separate views. The export view supports XLSX and CSV and can export selected columns. The import template endpoint can provide a blank spreadsheet template. The import view processes uploaded data through the resource/import-export code.

### Screen 3 — Device details

**Template:** `catalog/templates/catalog/device_detail.html`  
**View:** `DeviceDetailView`  
**Route pattern:** `/device/<id>`

The page shows the selected device's information in two main cards:

**Summary card**
- Status and substatus
- Customer
- Department
- Location

**Hardware card**
- Model
- Configuration (RAM, storage, generation, cores)
- Type
- Serial number
- Asset tag
- Warranty end
- Software

A transfer-records table appears below. It lists movement documents associated with the device, with date, reason, from/to department and a link to open the transfer.

There is also a **Back to devices** action.

### Screen 4 — Edit device

**Template:** `catalog/templates/catalog/device_edit.html`  
**View:** `DeviceUpdateView`  
**Route pattern:** `/device/<id>/edit/`

This page presents an edit form inside a card. It contains the same main device fields used in quick-add, including hostname, model, configuration, type, serial, tag, customer, location, status, substatus, software and notes.

Actions:

- **Save changes** — submits the form.
- **Cancel** — returns to the device list.
- **Back to devices** — returns to the catalogue.
- **View device** — opens the device detail page.

The template includes `device_customer_location_sync.html`, which contains additional customer/location synchronization behavior.

### Screen 5 — Customers

**List template:** `catalog/templates/catalog/customer_list.html`  
**Detail template:** `catalog/templates/catalog/customer_detail.html`

The customer list shows a table with customer name, department and location. A customer name links to the customer detail page. The page includes search and, for staff users, a link to manage customers in Django admin.

The customer detail page has:

- A **Details** card with department and location.
- An **Assigned assets** table showing the devices assigned to that customer.

The assigned asset table includes hostname, model, configuration, serial, type, tag and status. Device hostnames link to the corresponding device detail pages.

### Screen 6 — Tracking / transfer records

**List template:** `catalog/templates/catalog/tracker_list.html`  
**Detail template:** `catalog/templates/catalog/tracker_detail.html`

The Tracking list is for transfer records such as deployments, moves and refreshes. Its table includes description, customer, reason, from/to department, model and serial number. Clicking a description opens the transfer document.

The transfer detail page is organized into cards:

- **Document** — reason, created/updated dates and a reason badge.
- **Departments** — from and to departments.
- **Customers** — from and to customers.
- **Equipment in this transfer** — linked device rows.

The detail page includes **Print**, **Back to tracking**, and (for staff) **Edit in admin** actions. Print styling hides the sidebar, top bar, non-print actions and footer.

The template maps tracker reason codes to labels such as Deploy, Stock, Refresh and Stolen.

### Screen 7 — Search results

**Template:** `catalog/templates/search_result.html`  
**View:** `SearchResultsView`  
**Route:** `/search/`

The page displays the submitted search query and a results table with hostname, model, configuration, customer, serial, type, tag and status. Device hostnames and customer names link to their detail pages. DataTables is initialized on the results table to provide paging and table controls.

### Screen 8 — Inventory and labels

**Templates:** inventory-related templates in `catalog/templates/`  
**Views:** `InventoryListView` and `InventoryLabelsListView`  
**Routes:** `/inventorys/` and `/inventorys/labels/`

The shared sidebar links to Inventory. The code also exposes an inventory-labels route. The ZIP includes inventory templates (including `inv.html` and `inv_labels.html`), indicating a separate inventory view and label-oriented output. The precise field layout and behavior should be read from those templates and their corresponding view methods before making detailed claims about every label or print action.

### Screen 9 — Device scan / QR-style public record

**Templates:** `catalog/templates/catalog/device_scan.html` and `device_scan_public.html`  
**Views:** `DeviceScanView` and `DevicePublicScanView`  
**Routes:** `/device/<id>/scan/` and `/p/asset/`

The authenticated scan page shows a compact, centered asset summary with hostname, model, configuration, software (when present), service tag, serial, customer, recorded date, status and location.

The public scan template is a read-only asset record. The view builds a signed token from the device ID using Django signing and a dedicated salt. The public URL can use `PUBLIC_SCAN_BASE_URL` from settings when configured; otherwise it uses the current request's host to build the absolute URL.

The public scan page is deliberately simpler than the full application and includes a read-only footer label.

### Screen 10 — Login and Django admin

The ZIP includes a `login.html` template and Django admin registration in `catalog/admin.py`. The shared sidebar includes an Admin link. The exact login screen appearance is defined by its template. Admin screens are Django's admin interface rather than the custom catalog page templates.

---

## 6. URL / screen map

The app's `catalog/urls.py` defines these important routes:

| Route | Name | Purpose |
|---|---|---|
| `/` | `index1` | Dashboard |
| `/devices/` | `devices` | Device list and quick-add |
| `/devices/export/xlsx/` | `devices-export` | Device spreadsheet export |
| `/devices/import/template/` | `devices-import-template` | Download import template |
| `/devices/import/` | `devices-import` | Import device spreadsheet |
| `/device/<pk>` | `device-detail` | Device details |
| `/device/<pk>/edit/` | `device-edit` | Edit device |
| `/device/<pk>/scan/` | `device-scan` | Authenticated scan summary |
| `/p/asset/` | `device-public-scan` | Token-based public scan page |
| `/customers/` | `customers` | Customer list |
| `/customer/<pk>` | `customer_detail` | Customer details |
| `/trackers/` | `trackers` | Transfer list |
| `/tracker/<pk>` | `tracker_detail` | Transfer detail |
| `/search/` | `search_result` | Search results |
| `/inventorys/` | `inventory` | Inventory |
| `/inventorys/labels/` | `inventory_labels` | Inventory labels |

The route names above are application route names; project-level prefixes or authentication redirects may affect the final URL in a deployed environment.

## 7. Backend logic and important classes

### `catalog/views.py`

| View/function | Responsibility |
|---|---|
| `index` | Calculates dashboard metrics and renders dashboard |
| `DeviceListView` | Lists devices and handles quick-add POST |
| `DeviceExportView` | Exports all or selected device fields as XLSX/CSV |
| `DeviceImportTemplateView` | Generates an empty import spreadsheet |
| `DeviceImportView` | Handles device spreadsheet import |
| `DeviceUpdateView` | Updates an existing device |
| `DeviceScanView` | Renders authenticated scan details |
| `DevicePublicScanView` | Validates signed token and renders public scan record |
| `DeviceDetailView` | Displays device and associated transfer records |
| `CustomerListView` | Lists customers |
| `CustomerDetailView` | Displays customer and assigned devices |
| `TrackerListView` | Lists transfer records |
| `TrackerDetailView` | Displays a transfer document |
| `SearchResultsView` | Searches device records |
| `InventoryListView` | Displays inventory |
| `InventoryLabelsListView` | Displays inventory labels |
| `_customer_location_map` | Builds customer-to-location mapping for device forms |
| `build_public_device_scan_url` | Builds a signed public scan URL for a device |

`LoginRequiredMixin` and `@login_required` are used on the main application views. The public scan endpoint is designed for token-based access rather than normal authenticated access.

### `catalog/forms.py`

`DeviceQuickAddForm` is a Django `ModelForm` based on `Device`. It explicitly lists the fields shown in the Add asset modal, sets hostname and model as required, configures Bootstrap form widgets, and orders dropdown querysets for models, configurations, customers, types and locations.

### `catalog/resources.py`

This module is imported by the views for spreadsheet operations. It provides `DevicelistResource`, export field definitions and the allowed export field list. It is the key place to inspect when changing spreadsheet column mappings or import/export behavior.

### `catalog/signals.py`

This file contains Django signal handlers. It should be reviewed alongside the model operations if changing automatic side effects triggered by saves/deletes. The uploaded source includes the file, but this guide does not assume behavior beyond what its implementation establishes.

## 8. Typical user journeys

### Add a new asset

```text
Open Devices
   |
   v
Click Add asset
   |
   v
Enter device and assignment information
   |
   v
Submit form
   |
   +---- Invalid --> Show validation errors in modal
   |
   +---- Valid ----> Save Device record
                         |
                         v
                 Success message
                         |
                         v
                  Return to Devices
```

### Find and inspect an asset

```text
Open Devices / Search
        |
        v
Enter hostname, tag or serial
        |
        v
Open matching device
        |
        v
Review Summary + Hardware
        |
        v
Review related transfer records
```

### Review a transfer

```text
Open Tracking
     |
     v
Select transfer description
     |
     v
Review reason, departments and customers
     |
     v
Review linked equipment
     |
     +--> Open device
     +--> Print transfer document
```

### Import/export

- Export is initiated from the Devices page and handled by `DeviceExportView`.
- The export supports XLSX and CSV, with selected fields accepted by POST.
- The import-template endpoint generates a blank file with the configured export/import headers.
- The import endpoint handles uploaded spreadsheet data using the resource/import-export integration.
- The exact validation and row-error behavior should be checked in the full `DeviceImportView` and `resources.py` before documenting operational rules.

## 9. Configuration and setup notes

The Django settings file shows:

- `DEBUG` is read from an environment variable and defaults to `True`.
- `ALLOWED_HOSTS` is environment-driven, with localhost defaults in debug mode.
- Database configuration is present in `settings.py`; check that file and the deployment environment to identify the actual database used in a target installation.
- The configured timezone in the source is `UTC`.
- Static files use Django's static-file configuration.
- The login URL is `/accounts/login/`.

**Important deployment caution:** do not deploy with `DEBUG=True`. Set a secure `SECRET_KEY`, configure `ALLOWED_HOSTS`, use production database credentials, and review HTTPS, static-file serving, authentication and permissions before exposing the application.

The ZIP does not include a dependency lockfile or `requirements.txt`, so do not assume package versions from this document. The README and settings should be used as starting points, then dependencies should be confirmed from the environment that currently runs the application.

## 10. What to inspect when changing the application

| If you want to change… | Start with… |
|---|---|
| Dashboard metrics | `catalog/views.py` → `index`; `index1.html` |
| Device fields / database schema | `catalog/models.py` → `Device`; migrations |
| Add asset modal | `device_list.html`; `catalog/forms.py`; `DeviceListView` |
| Device list columns | `device_list.html`; `DeviceListView` |
| Device detail layout | `device_detail.html`; `DeviceDetailView` |
| Edit behavior | `device_edit.html`; `DeviceUpdateView` |
| Customer screens | `customer_list.html`, `customer_detail.html`; customer views |
| Tracking screens | `tracker_list.html`, `tracker_detail.html`; tracker views |
| Search behavior | `SearchResultsView`; `search_result.html` |
| Spreadsheet columns | `catalog/resources.py`; import/export views |
| Inventory and labels | `inv.html`, `inv_labels.html`; inventory views |
| Sidebar/navigation | `base_generic.html`; `catalog/urls.py` |
| Styling and responsive behavior | `base_generic.html`, `catalog/static/css/`, Bootstrap assets |
| Public scan links | `build_public_device_scan_url`, `DevicePublicScanView`, scan templates |
| Admin interface | `catalog/admin.py` |

## 11. Review observations and items to verify

These are review notes, not claims that the application is currently broken:

1. **Dependency manifest:** no `requirements.txt` was found in the uploaded project files. Add a reproducible dependency manifest for setup and deployment.
2. **Production settings:** `DEBUG` defaults to `True`; production must explicitly configure it to `False` and provide the required environment settings.
3. **Public scan exposure:** the public scan page intentionally reveals selected device information to anyone holding a valid signed link. Confirm that the exposed fields are appropriate for the organization's security/privacy requirements and that token/link handling matches the intended policy.
4. **Import behavior:** test imports with valid rows, invalid rows, duplicate assets and missing references in a safe environment before using bulk import in production.
5. **Model validation:** review the device status/substatus choices and related admin/form validation when changing lifecycle rules.
6. **UI verification:** run the project locally with representative data to confirm actual responsive layout, modal behavior, table controls, scan/print output and empty/error states. This document describes the intended UI inferred from templates, not a browser-tested rendering.
7. **Git contents:** the uploaded ZIP includes `.git` internals. Avoid including repository metadata or Python `__pycache__` files in a distributable source archive unless specifically required.

## 12. Quick summary

This codebase is a Django-based IT asset management application. Its central workflow is managing devices and their assignments, with supporting customer, inventory and transfer tracking screens. The custom UI is built from Django templates with Bootstrap and DataTables. The most important starting points for understanding the application are:

1. `catalog/models.py` — what data exists.
2. `catalog/views.py` — what the application does with that data.
3. `catalog/urls.py` — how pages/actions are reached.
4. `catalog/templates/base_generic.html` — the shared UI shell.
5. `catalog/templates/catalog/device_list.html` — the main asset-management screen.
6. `catalog/resources.py` — spreadsheet import/export behavior.

---

*End of guide.*

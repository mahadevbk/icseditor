import datetime
import uuid
import streamlit as st

# Native iCalendar (.ics) parser and generator for Streamlit Cloud compatibility,
# with smart recurrence detection (Annual, Monthly, Weekly, Daily, One-time).

st.set_page_config(
    page_title="ICS Calendar Editor",
    page_icon="📅",
    layout="centered",
    initial_sidebar_state="collapsed",
)

# Mobile-first dark navy styling with high contrast and responsive spacing
st.markdown(
    """
    <style>
    [data-testid="stAppViewContainer"], .stApp {
        background-color: #081226;
        color: #F1F5F9;
    }
    [data-testid="stSidebar"], [data-testid="collapsedControl"] {
        display: none;
    }
    .block-container {
        padding-top: 1.2rem;
        padding-bottom: 5rem;
        padding-left: 1rem;
        padding-right: 1rem;
        max-width: 780px;
    }
    div[data-testid="stMetricValue"] {
        font-size: 18px;
        font-weight: 600;
        color: #F8FAFC;
    }
    div[data-testid="stDownloadButton"] > button,
    div[data-testid="stButton"] > button {
        width: 100%;
        white-space: nowrap;
        padding-left: 0.4rem;
        padding-right: 0.4rem;
    }
    .st-key-top_upload_btn button {
        background-color: #0F766E !important;
        border: 1px solid #14B8A6 !important;
        color: #FFFFFF !important;
    }
    .st-key-top_upload_btn button:hover {
        background-color: #115E59 !important;
    }
    .st-key-top_create_btn button {
        background-color: #0284C7 !important;
        border: 1px solid #38BDF8 !important;
        color: #FFFFFF !important;
    }
    .st-key-top_create_btn button:hover {
        background-color: #0369A1 !important;
    }
    .st-key-top_download_btn button {
        background-color: #4F46E5 !important;
        border: 1px solid #818CF8 !important;
        color: #FFFFFF !important;
    }
    .st-key-top_download_btn button:hover {
        background-color: #4338CA !important;
    }
    .card {
        padding: 14px;
        border-radius: 10px;
        background-color: #102142;
        border: 1px solid #243B6B;
        margin-bottom: 8px;
        color: #F1F5F9;
        overflow-wrap: anywhere;
    }
    .card-header {
        display: flex;
        flex-wrap: wrap;
        justify-content: space-between;
        align-items: center;
        gap: 6px;
        margin-bottom: 8px;
    }
    .card-title {
        font-size: 16px;
        font-weight: 600;
        color: #F8FAFC;
        line-height: 1.3;
    }
    .card-meta {
        font-size: 13px;
        color: #CBD5E1;
        line-height: 1.45;
        margin-bottom: 4px;
    }
    .card-desc {
        font-size: 13px;
        color: #94A3B8;
        border-left: 2px solid #38BDF8;
        padding-left: 8px;
        margin-top: 8px;
        line-height: 1.4;
    }
    .badge-annual {
        background-color: #0C4A6E;
        color: #7DD3FC;
        padding: 3px 8px;
        border-radius: 6px;
        font-size: 11px;
        font-weight: 600;
        white-space: nowrap;
    }
    .badge-recurring {
        background-color: #1E3A8A;
        color: #93C5FD;
        padding: 3px 8px;
        border-radius: 6px;
        font-size: 11px;
        font-weight: 600;
        white-space: nowrap;
    }
    .badge-once {
        background-color: #1E293B;
        color: #CBD5E1;
        padding: 3px 8px;
        border-radius: 6px;
        font-size: 11px;
        font-weight: 600;
        white-space: nowrap;
    }
    @media (max-width: 640px) {
        .block-container {
            padding-top: 0.9rem;
            padding-left: 0.75rem;
            padding-right: 0.75rem;
        }
        [data-testid="stHorizontalBlock"]:has([data-testid="stDownloadButton"]) {
            display: flex !important;
            flex-direction: row !important;
            flex-wrap: nowrap !important;
            gap: 0.4rem !important;
        }
        [data-testid="stHorizontalBlock"]:has([data-testid="stDownloadButton"]) > div {
            flex: 1 1 0 !important;
            min-width: 0 !important;
            width: auto !important;
        }
        [data-testid="stHorizontalBlock"]:has([data-testid="stDownloadButton"]) button {
            font-size: 13px !important;
            padding: 0.4rem 0.25rem !important;
        }
        .card {
            padding: 12px;
        }
        .card-title {
            font-size: 15px;
        }
    }
    </style>
    """,
    unsafe_allow_html=True,
)


def make_unique_uid(raw_uid, seen_uids):
    """Return a unique UID string across the current event list."""
    candidate = (raw_uid or "").strip()
    if not candidate or candidate in seen_uids:
        candidate = f"evt_{uuid.uuid4().hex[:12]}"
    seen_uids.add(candidate)
    return candidate


# --- Helper Functions for ICS Parsing & Formatting ---

def parse_ics_date(date_str):
    """Parse an ICS date or datetime string into (date, time_or_none)."""
    date_str = date_str.strip().split(";")[0].split(":")[-1]
    clean_str = date_str.replace("Z", "")
    if "T" in clean_str:
        try:
            dt = datetime.datetime.strptime(clean_str[:15], "%Y%m%dT%H%M%S")
            return dt.date(), dt.time()
        except ValueError:
            pass
    try:
        dt = datetime.datetime.strptime(clean_str[:8], "%Y%m%d")
        return dt.date(), None
    except ValueError:
        return datetime.date.today(), None


def format_ics_date(d, t=None):
    """Format a date and optional time into an ICS string."""
    if t is not None:
        return f"{d.strftime('%Y%m%d')}T{t.strftime('%H%M%S')}"
    return d.strftime("%Y%m%d")


def detect_recurrence_type(rrule_str, summary=""):
    """Inspect RRULE and summary text to classify event recurrence."""
    if not rrule_str:
        s_lower = summary.lower()
        if any(w in s_lower for w in ["birthday", "anniversary", "annual", "every year"]):
            return "Annual Reminder"
        return "One-time Event"

    rrule_upper = rrule_str.upper()
    if "FREQ=YEARLY" in rrule_upper:
        return "Annual Reminder"
    if "FREQ=MONTHLY" in rrule_upper:
        return "Monthly Reminder"
    if "FREQ=WEEKLY" in rrule_upper:
        return "Weekly Routine"
    if "FREQ=DAILY" in rrule_upper:
        return "Daily Routine"

    return "Recurring Event"


def parse_ics_content(content_str):
    """Parse raw ICS content into a list of event dictionaries with unique UIDs."""
    events = []
    seen_uids = set()
    current_event = None

    lines = []
    for line in content_str.splitlines():
        if line.startswith(" ") or line.startswith("\t"):
            if lines:
                lines[-1] += line[1:]
        else:
            lines.append(line)

    for line in lines:
        line = line.strip()
        if not line:
            continue

        if line.startswith("BEGIN:VEVENT"):
            current_event = {
                "UID": "",
                "SUMMARY": "Untitled Event",
                "DESCRIPTION": "",
                "DTSTART_DATE": datetime.date.today(),
                "DTSTART_TIME": None,
                "RRULE": "",
                "LOCATION": "",
            }
        elif line.startswith("END:VEVENT") and current_event:
            current_event["UID"] = make_unique_uid(current_event["UID"], seen_uids)
            current_event["RECURRENCE"] = detect_recurrence_type(
                current_event["RRULE"], current_event["SUMMARY"]
            )
            events.append(current_event)
            current_event = None
        elif current_event:
            parts = line.split(":", 1)
            if len(parts) == 2:
                key_raw, val = parts
                key = key_raw.split(";")[0].upper()
                val = val.replace("\\,", ",").replace("\\;", ";").replace("\\n", "\n")

                if key == "SUMMARY":
                    current_event["SUMMARY"] = val
                elif key == "DESCRIPTION":
                    current_event["DESCRIPTION"] = val
                elif key == "DTSTART":
                    d, t = parse_ics_date(val)
                    current_event["DTSTART_DATE"] = d
                    current_event["DTSTART_TIME"] = t
                elif key == "RRULE":
                    current_event["RRULE"] = val
                elif key == "LOCATION":
                    current_event["LOCATION"] = val
                elif key == "UID":
                    current_event["UID"] = val

    return events


def generate_ics_content(events):
    """Generate RFC 5545 iCalendar content from event dictionaries."""
    lines = [
        "BEGIN:VCALENDAR",
        "VERSION:2.0",
        "PRODID:-//Smart ICS Editor//Streamlit App//EN",
        "CALSCALE:GREGORIAN",
    ]
    for ev in events:
        lines.append("BEGIN:VEVENT")
        lines.append(f"UID:{ev.get('UID') or f'evt_{uuid.uuid4().hex[:12]}'}")

        dt_start_str = format_ics_date(ev["DTSTART_DATE"], ev.get("DTSTART_TIME"))
        if ev.get("DTSTART_TIME") is None:
            lines.append(f"DTSTART;VALUE=DATE:{dt_start_str}")
        else:
            lines.append(f"DTSTART:{dt_start_str}")

        summary_escaped = (
            ev["SUMMARY"].replace(",", "\\,").replace(";", "\\;").replace("\n", "\\n")
        )
        lines.append(f"SUMMARY:{summary_escaped}")

        desc_escaped = (
            ev.get("DESCRIPTION", "")
            .replace(",", "\\,")
            .replace(";", "\\;")
            .replace("\n", "\\n")
        )
        lines.append(f"DESCRIPTION:{desc_escaped}")

        if ev.get("LOCATION"):
            loc_escaped = (
                ev["LOCATION"]
                .replace(",", "\\,")
                .replace(";", "\\;")
                .replace("\n", "\\n")
            )
            lines.append(f"LOCATION:{loc_escaped}")

        if ev.get("RRULE"):
            lines.append(f"RRULE:{ev['RRULE']}")

        lines.append("END:VEVENT")
    lines.append("END:VCALENDAR")
    return "\n".join(lines)


# --- Session State Initialization ---

if "events" not in st.session_state:
    st.session_state.events = [
        {
            "UID": "demo-1",
            "SUMMARY": "Mom's Birthday 🎂",
            "DESCRIPTION": "Annual reminder - Buy flowers and call mom!",
            "DTSTART_DATE": datetime.date(2026, 5, 14),
            "DTSTART_TIME": None,
            "RRULE": "FREQ=YEARLY",
            "RECURRENCE": "Annual Reminder",
            "LOCATION": "Family Home",
        },
        {
            "UID": "demo-2",
            "SUMMARY": "Monthly Team Sync 👥",
            "DESCRIPTION": "Review department KPIs and roadmap.",
            "DTSTART_DATE": datetime.date(2026, 1, 5),
            "DTSTART_TIME": datetime.time(10, 0),
            "RRULE": "FREQ=MONTHLY",
            "RECURRENCE": "Monthly Reminder",
            "LOCATION": "Conference Room B / Zoom",
        },
        {
            "UID": "demo-3",
            "SUMMARY": "Dentist Appointment 🦷",
            "DESCRIPTION": "Routine cleaning and check-up",
            "DTSTART_DATE": datetime.date(2026, 12, 18),
            "DTSTART_TIME": datetime.time(14, 30),
            "RRULE": "",
            "RECURRENCE": "One-time Event",
            "LOCATION": "Dental Care Suite 402",
        },
    ]

if "editing_uid" not in st.session_state:
    st.session_state.editing_uid = None

if "show_create_form" not in st.session_state:
    st.session_state.show_create_form = False

if "show_upload_box" not in st.session_state:
    st.session_state.show_upload_box = False

if "last_uploaded_file_id" not in st.session_state:
    st.session_state.last_uploaded_file_id = None


# --- Header & Top 3-Column Action Row (1 Row, 3 Columns) ---

st.title("📅 ICS Calendar Editor")

ics_string = generate_ics_content(st.session_state.events)

act_col1, act_col2, act_col3 = st.columns(3)
with act_col1:
    if st.button("Upload", use_container_width=True, key="top_upload_btn"):
        st.session_state.show_upload_box = not st.session_state.show_upload_box
with act_col2:
    if st.button("Create", use_container_width=True, type="primary", key="top_create_btn"):
        st.session_state.show_create_form = True
        st.session_state.editing_uid = None
        st.session_state.show_upload_box = False
with act_col3:
    st.download_button(
        label="Download",
        data=ics_string,
        file_name="calendar_updated.ics",
        mime="text/calendar",
        use_container_width=True,
        key="top_download_btn",
    )

if st.session_state.show_upload_box:
    uploaded_file = st.file_uploader(
        "Upload an .ics file",
        type=["ics"],
        help="Select an .ics file to load events into the editor",
    )
    if uploaded_file is not None:
        file_id = f"{uploaded_file.name}_{uploaded_file.size}"
        if file_id != st.session_state.last_uploaded_file_id:
            try:
                content = uploaded_file.getvalue().decode("utf-8", errors="ignore")
                parsed_events = parse_ics_content(content)
                if parsed_events:
                    st.session_state.events = parsed_events
                    st.session_state.last_uploaded_file_id = file_id
                    st.session_state.editing_uid = None
                    st.session_state.show_create_form = False
                    st.session_state.show_upload_box = False
                    st.success(f"Loaded {len(parsed_events)} events!")
                    st.rerun()
                else:
                    st.warning("No valid events found in file.")
            except Exception as e:
                st.error(f"Error reading file: {e}")


# --- Collapsible Summary Counts ---

total_ev = len(st.session_state.events)
annual_ev = sum(
    1 for e in st.session_state.events if e.get("RECURRENCE") == "Annual Reminder"
)
recurring_ev = sum(
    1
    for e in st.session_state.events
    if e.get("RECURRENCE")
    in ["Monthly Reminder", "Weekly Routine", "Daily Routine", "Recurring Event"]
)
onetime_ev = sum(
    1 for e in st.session_state.events if e.get("RECURRENCE") == "One-time Event"
)

with st.expander("📊 Summary & Counts", expanded=False):
    m1, m2 = st.columns(2)
    m1.metric("Total", total_ev)
    m2.metric("Annual", annual_ev)
    m3, m4 = st.columns(2)
    m3.metric("Recurring", recurring_ev)
    m4.metric("Once", onetime_ev)


# --- Search & Filter ---

search_query = (
    st.text_input(
        "🔍 Search",
        "",
        placeholder="Search title, notes, or location...",
        label_visibility="collapsed",
    )
    .strip()
    .lower()
)

filter_type = st.selectbox(
    "Filter by category",
    [
        "All Types",
        "Annual Reminders",
        "Other Recurring (Monthly/Weekly/Daily)",
        "One-time Events",
    ],
    label_visibility="collapsed",
)

st.markdown("---")


# --- Create / Edit Form ---

if st.session_state.show_create_form or st.session_state.editing_uid:
    is_edit = st.session_state.editing_uid is not None
    target_event = (
        next(
            (e for e in st.session_state.events if e["UID"] == st.session_state.editing_uid),
            None,
        )
        if is_edit
        else None
    )

    if is_edit and target_event is not None:
        st.subheader(f"✏️ Edit: {target_event['SUMMARY']}")
    else:
        is_edit = False
        target_event = None
        st.subheader("➕ New Event")

    def_summary = target_event["SUMMARY"] if is_edit else ""
    def_desc = target_event["DESCRIPTION"] if is_edit else ""
    def_date = target_event["DTSTART_DATE"] if is_edit else datetime.date.today()
    def_has_time = is_edit and target_event["DTSTART_TIME"] is not None
    def_time = (
        target_event["DTSTART_TIME"]
        if (is_edit and def_has_time)
        else datetime.time(9, 0)
    )
    def_loc = target_event["LOCATION"] if is_edit else ""

    rec_val = target_event["RECURRENCE"] if is_edit else "One-time Event"
    rec_options = [
        "One-time Event",
        "Annual Reminder",
        "Monthly Reminder",
        "Weekly Routine",
        "Daily Routine",
    ]
    if rec_val not in rec_options:
        rec_options.append(rec_val)
    def_rec_idx = rec_options.index(rec_val)

    with st.form("event_form", clear_on_submit=False):
        summary = st.text_input(
            "Title *",
            value=def_summary,
            placeholder="e.g. Grandma's Birthday, Car Insurance Due",
        )
        date_val = st.date_input("Date *", value=def_date)
        has_time = st.checkbox("Include specific time", value=def_has_time)
        time_val = st.time_input("Time", value=def_time) if has_time else None

        rec_type = st.selectbox("Frequency", rec_options, index=def_rec_idx)
        location = st.text_input(
            "Location / Link",
            value=def_loc,
            placeholder="e.g. Zoom, Home, Clinic",
        )
        description = st.text_area(
            "Notes / Description",
            value=def_desc,
            placeholder="Add details or notes...",
        )

        submit_col, cancel_col = st.columns(2)
        with submit_col:
            submit_label = "Update" if is_edit else "Save"
            submitted = st.form_submit_button(
                submit_label, type="primary", use_container_width=True
            )
        with cancel_col:
            if st.form_submit_button("Cancel", use_container_width=True):
                st.session_state.show_create_form = False
                st.session_state.editing_uid = None
                st.rerun()

        if submitted:
            if not summary.strip():
                st.error("Title cannot be empty!")
            else:
                rrule_map = {
                    "Annual Reminder": "FREQ=YEARLY",
                    "Monthly Reminder": "FREQ=MONTHLY",
                    "Weekly Routine": "FREQ=WEEKLY",
                    "Daily Routine": "FREQ=DAILY",
                    "One-time Event": "",
                }
                rrule = rrule_map.get(rec_type, "")

                new_event = {
                    "UID": (
                        target_event["UID"]
                        if is_edit
                        else f"evt_{uuid.uuid4().hex[:12]}"
                    ),
                    "SUMMARY": summary.strip(),
                    "DESCRIPTION": description,
                    "DTSTART_DATE": date_val,
                    "DTSTART_TIME": time_val if has_time else None,
                    "RRULE": rrule,
                    "RECURRENCE": rec_type,
                    "LOCATION": location,
                }

                if is_edit:
                    for idx, ev in enumerate(st.session_state.events):
                        if ev["UID"] == target_event["UID"]:
                            st.session_state.events[idx] = new_event
                    st.success("Updated!")
                else:
                    st.session_state.events.append(new_event)
                    st.success("Added!")

                st.session_state.show_create_form = False
                st.session_state.editing_uid = None
                st.rerun()

    st.markdown("---")


# --- Filtered & Sorted Event List ---

filtered_events = []
for ev in st.session_state.events:
    match_search = (
        search_query in ev["SUMMARY"].lower()
        or search_query in ev.get("DESCRIPTION", "").lower()
        or search_query in ev.get("LOCATION", "").lower()
    )

    rec = ev.get("RECURRENCE", "One-time Event")
    match_filter = True
    if filter_type == "Annual Reminders":
        match_filter = rec == "Annual Reminder"
    elif filter_type == "Other Recurring (Monthly/Weekly/Daily)":
        match_filter = rec in [
            "Monthly Reminder",
            "Weekly Routine",
            "Daily Routine",
            "Recurring Event",
        ]
    elif filter_type == "One-time Events":
        match_filter = rec == "One-time Event"

    if match_search and match_filter:
        filtered_events.append(ev)

filtered_events.sort(
    key=lambda e: (e["DTSTART_DATE"], e.get("DTSTART_TIME") or datetime.time(0, 0))
)

if not filtered_events:
    st.info("No matching events found.")
else:
    st.caption(f"Showing {len(filtered_events)} item(s)")

    for idx, ev in enumerate(filtered_events):
        uid = ev["UID"]
        date_str = ev["DTSTART_DATE"].strftime("%b %d, %Y")
        time_str = (
            f" · {ev['DTSTART_TIME'].strftime('%I:%M %p')}"
            if ev.get("DTSTART_TIME")
            else ""
        )
        weekday_str = ev["DTSTART_DATE"].strftime("%a")

        rec_label = ev.get("RECURRENCE", "One-time Event")
        if rec_label == "Annual Reminder":
            badge_html = '<span class="badge-annual">🔁 Annual</span>'
        elif rec_label == "One-time Event":
            badge_html = '<span class="badge-once">📅 Once</span>'
        else:
            badge_html = f'<span class="badge-recurring">🔁 {rec_label.split()[0]}</span>'

        location_html = (
            f'<div class="card-meta">📍 {ev["LOCATION"]}</div>' if ev.get("LOCATION") else ""
        )
        desc_html = (
            f'<div class="card-desc">{ev["DESCRIPTION"]}</div>'
            if ev.get("DESCRIPTION")
            else ""
        )

        st.markdown(
            f"""
            <div class="card">
                <div class="card-header">
                    <span class="card-title">{ev['SUMMARY']}</span>
                    {badge_html}
                </div>
                <div class="card-meta">📅 <strong>{weekday_str}, {date_str}{time_str}</strong></div>
                {location_html}
                {desc_html}
            </div>
            """,
            unsafe_allow_html=True,
        )

        btn_col1, btn_col2 = st.columns(2)
        with btn_col1:
            if st.button("✏️ Edit", key=f"edit_{idx}_{uid}", use_container_width=True):
                st.session_state.editing_uid = uid
                st.session_state.show_create_form = True
                st.rerun()
        with btn_col2:
            if st.button(
                "🗑️ Delete",
                key=f"del_{idx}_{uid}",
                type="secondary",
                use_container_width=True,
            ):
                st.session_state.events = [
                    e for e in st.session_state.events if e["UID"] != uid
                ]
                if st.session_state.editing_uid == uid:
                    st.session_state.editing_uid = None
                    st.session_state.show_create_form = False
                st.rerun()

        st.markdown("<div style='margin-bottom: 12px;'></div>", unsafe_allow_html=True)

"""
Streamlit UI for Business Acquisition Assistant - Phase 1 MVP
"""
import streamlit as st
import requests
import pandas as pd
from typing import Optional

# API configuration
API_BASE_URL = "http://localhost:8000/api/v1"


def format_currency(value: Optional[float]) -> str:
    """Format number as currency."""
    if value is None:
        return "N/A"
    return f"${value:,.2f}"


def format_percentage(value: Optional[float]) -> str:
    """Format number as percentage."""
    if value is None:
        return "N/A"
    return f"{value:.1f}%"


def extract_from_url(url: str):
    """Call API to extract business from URL."""
    try:
        response = requests.post(
            f"{API_BASE_URL}/businesses/extract",
            json={"url": url},
            timeout=30
        )
        response.raise_for_status()
        return response.json()
    except requests.exceptions.RequestException as e:
        return {"status": "failed", "error": str(e)}


def extract_from_screenshot(uploaded_file):
    """Call API to extract business from screenshot."""
    try:
        files = {"file": (uploaded_file.name, uploaded_file.getvalue(), uploaded_file.type)}
        response = requests.post(
            f"{API_BASE_URL}/businesses/extract-screenshot",
            files=files,
            timeout=60
        )
        response.raise_for_status()
        return response.json()
    except requests.exceptions.RequestException as e:
        return {"status": "failed", "error": str(e)}


def create_manual_business(data: dict):
    """Call API to create manual business entry."""
    try:
        response = requests.post(
            f"{API_BASE_URL}/businesses/manual",
            json=data,
            timeout=10
        )
        response.raise_for_status()
        return response.json()
    except requests.exceptions.RequestException as e:
        return None


def get_businesses(filters: dict = None):
    """Get list of businesses from API."""
    try:
        params = filters or {}
        response = requests.get(
            f"{API_BASE_URL}/businesses",
            params=params,
            timeout=10
        )
        response.raise_for_status()
        return response.json()
    except requests.exceptions.RequestException as e:
        st.error(f"Error fetching businesses: {e}")
        return None


def get_business_detail(business_id: int):
    """Get detailed business information."""
    try:
        response = requests.get(
            f"{API_BASE_URL}/businesses/{business_id}",
            timeout=10
        )
        response.raise_for_status()
        return response.json()
    except requests.exceptions.RequestException as e:
        st.error(f"Error fetching business details: {e}")
        return None


def compare_businesses(business_ids: list):
    """Compare multiple businesses."""
    try:
        ids_str = ",".join(map(str, business_ids))
        response = requests.get(
            f"{API_BASE_URL}/businesses/compare/multiple",
            params={"ids": ids_str},
            timeout=10
        )
        response.raise_for_status()
        return response.json()
    except requests.exceptions.RequestException as e:
        st.error(f"Error comparing businesses: {e}")
        return None


def get_statistics():
    """Get database statistics."""
    try:
        response = requests.get(f"{API_BASE_URL}/statistics", timeout=10)
        response.raise_for_status()
        return response.json()
    except:
        return None


# Page configuration
st.set_page_config(
    page_title="Business Acquisition Assistant",
    page_icon="💼",
    layout="wide"
)

# Main title
st.title("💼 Business Acquisition Assistant")
st.markdown("AI-powered system to aggregate, analyze, and compare small businesses for acquisition")

# Sidebar navigation
page = st.sidebar.radio(
    "Navigation",
    ["Dashboard", "Add Business", "Browse Businesses", "Compare Businesses"]
)

# Dashboard page
if page == "Dashboard":
    st.header("Dashboard")

    stats = get_statistics()
    if stats:
        col1, col2, col3 = st.columns(3)
        with col1:
            st.metric("Total Businesses", stats.get("total_businesses", 0))
        with col2:
            st.metric("Avg Asking Price", format_currency(stats.get("avg_asking_price")))
        with col3:
            st.metric("Avg Annual Revenue", format_currency(stats.get("avg_annual_revenue")))

    st.markdown("---")

    # Recent businesses
    st.subheader("Recent Businesses")
    data = get_businesses({"sort_by": "created_at", "limit": 10})
    if data and data.get("businesses"):
        businesses = data["businesses"]

        # Create DataFrame for display
        df_data = []
        for b in businesses:
            fm = b.get("financial_metrics") or {}
            df_data.append({
                "ID": b["id"],
                "Name": b["name"],
                "Industry": b.get("industry", "N/A"),
                "Location": b.get("location", "N/A"),
                "Asking Price": format_currency(b.get("asking_price")),
                "Annual Revenue": format_currency(fm.get("annual_revenue")),
                "Profit Margin": format_percentage(fm.get("profit_margin"))
            })

        df = pd.DataFrame(df_data)
        st.dataframe(df, use_container_width=True)
    else:
        st.info("No businesses in the database yet. Add one to get started!")

# Add Business page
elif page == "Add Business":
    st.header("Add Business")

    tab1, tab2, tab3 = st.tabs(["Extract from URL", "Upload Screenshot", "Manual Entry"])

    with tab1:
        st.subheader("Extract from URL")
        st.markdown("Paste a URL from a business listing, broker site, or marketplace. We'll automatically extract the key information using AI.")

        url = st.text_input("Business Listing URL", placeholder="https://example.com/business-for-sale")

        if st.button("Extract Business Data", type="primary"):
            if url:
                with st.spinner("Extracting business data... This may take 10-20 seconds."):
                    result = extract_from_url(url)

                if result.get("status") == "success":
                    st.success("Business extracted successfully!")

                    if result.get("warnings"):
                        st.warning("Warnings: " + ", ".join(result["warnings"]))

                    business = result.get("business")
                    if business:
                        col1, col2 = st.columns(2)

                        with col1:
                            st.markdown("**Basic Information**")
                            st.write(f"**Name:** {business.get('name')}")
                            st.write(f"**Industry:** {business.get('industry', 'N/A')}")
                            st.write(f"**Location:** {business.get('location', 'N/A')}")
                            st.write(f"**Asking Price:** {format_currency(business.get('asking_price'))}")
                            st.write(f"**Description:** {business.get('description', 'N/A')}")

                        with col2:
                            fm = business.get("financial_metrics") or {}
                            bd = business.get("business_details") or {}

                            st.markdown("**Financial Metrics**")
                            st.write(f"**Annual Revenue:** {format_currency(fm.get('annual_revenue'))}")
                            st.write(f"**EBITDA:** {format_currency(fm.get('ebitda'))}")
                            st.write(f"**Profit Margin:** {format_percentage(fm.get('profit_margin'))}")

                            st.markdown("**Business Details**")
                            st.write(f"**Employees:** {bd.get('employees_count', 'N/A')}")
                            st.write(f"**Years in Business:** {bd.get('years_in_business', 'N/A')}")

                elif result.get("status") == "partial":
                    st.warning("Extraction was partially successful. Some data may be missing.")
                    st.info("You can edit the business details manually after creation.")
                else:
                    st.error(f"Extraction failed: {result.get('error', 'Unknown error')}")
            else:
                st.error("Please enter a URL")

    with tab2:
        st.subheader("Upload Screenshot")
        st.markdown("Upload a screenshot of a business listing. Our AI will extract all visible information automatically.")
        st.info("💡 **Tip**: This bypasses website restrictions! Just take a screenshot of any business listing and upload it here.")

        uploaded_file = st.file_uploader(
            "Choose a screenshot image",
            type=["png", "jpg", "jpeg", "webp"],
            help="Upload a screenshot of a business listing from any website"
        )

        if uploaded_file is not None:
            # Show preview
            col1, col2 = st.columns([1, 2])
            with col1:
                st.image(uploaded_file, caption="Uploaded Screenshot")

            with col2:
                st.markdown("**File Details:**")
                st.write(f"- Filename: {uploaded_file.name}")
                st.write(f"- File size: {uploaded_file.size / 1024:.1f} KB")
                st.write(f"- Type: {uploaded_file.type}")

        if st.button("Extract from Screenshot", type="primary", disabled=uploaded_file is None):
            if uploaded_file:
                with st.spinner("Analyzing screenshot with vision AI... This may take 20-30 seconds."):
                    result = extract_from_screenshot(uploaded_file)

                if result.get("status") in ["success", "partial"]:
                    st.success("Business extracted from screenshot!")

                    if result.get("warnings"):
                        st.warning("Warnings: " + ", ".join(result["warnings"]))

                    business = result.get("business")
                    if business:
                        col1, col2 = st.columns(2)

                        with col1:
                            st.markdown("**Basic Information**")
                            st.write(f"**Name:** {business.get('name')}")
                            st.write(f"**Industry:** {business.get('industry', 'N/A')}")
                            st.write(f"**Location:** {business.get('location', 'N/A')}")
                            st.write(f"**Asking Price:** {format_currency(business.get('asking_price'))}")
                            st.write(f"**Description:** {business.get('description', 'N/A')}")

                        with col2:
                            fm = business.get("financial_metrics") or {}
                            bd = business.get("business_details") or {}

                            st.markdown("**Financial Metrics**")
                            st.write(f"**Annual Revenue:** {format_currency(fm.get('annual_revenue'))}")
                            st.write(f"**EBITDA:** {format_currency(fm.get('ebitda'))}")
                            st.write(f"**Profit Margin:** {format_percentage(fm.get('profit_margin'))}")

                            st.markdown("**Business Details**")
                            st.write(f"**Employees:** {bd.get('employees_count', 'N/A')}")
                            st.write(f"**Years in Business:** {bd.get('years_in_business', 'N/A')}")

                else:
                    st.error(f"Extraction failed: {result.get('error', 'Unknown error')}")
                    if result.get("warnings"):
                        st.warning("Issues: " + ", ".join(result["warnings"]))

    with tab3:
        st.subheader("Manual Entry")
        st.markdown("Manually enter business information for private listings or offline sources.")

        with st.form("manual_entry_form"):
            col1, col2 = st.columns(2)

            with col1:
                name = st.text_input("Business Name*", key="manual_name")
                industry = st.text_input("Industry", key="manual_industry")
                location = st.text_input("Location", key="manual_location")
                asking_price = st.number_input("Asking Price ($)", min_value=0.0, step=1000.0, key="manual_price")
                description = st.text_area("Description", key="manual_description")

            with col2:
                annual_revenue = st.number_input("Annual Revenue ($)", min_value=0.0, step=1000.0, key="manual_revenue")
                ebitda = st.number_input("EBITDA ($)", min_value=0.0, step=1000.0, key="manual_ebitda")
                profit_margin = st.number_input("Profit Margin (%)", min_value=0.0, max_value=100.0, step=0.1, key="manual_margin")
                employees = st.number_input("Number of Employees", min_value=0, step=1, key="manual_employees")
                years = st.number_input("Years in Business", min_value=0, step=1, key="manual_years")

            submitted = st.form_submit_button("Add Business", type="primary")

            if submitted:
                if not name:
                    st.error("Business name is required")
                else:
                    data = {
                        "name": name,
                        "industry": industry if industry else None,
                        "location": location if location else None,
                        "asking_price": asking_price if asking_price > 0 else None,
                        "description": description if description else None,
                        "annual_revenue": annual_revenue if annual_revenue > 0 else None,
                        "ebitda": ebitda if ebitda > 0 else None,
                        "profit_margin": profit_margin if profit_margin > 0 else None,
                        "employees_count": employees if employees > 0 else None,
                        "years_in_business": years if years > 0 else None
                    }

                    result = create_manual_business(data)
                    if result:
                        st.success(f"Business '{name}' added successfully!")
                    else:
                        st.error("Failed to add business")

# Browse Businesses page
elif page == "Browse Businesses":
    st.header("Browse Businesses")

    # Filters
    with st.expander("Filters"):
        col1, col2, col3 = st.columns(3)
        with col1:
            filter_industry = st.text_input("Industry")
        with col2:
            filter_min_revenue = st.number_input("Min Annual Revenue ($)", min_value=0.0, step=10000.0)
        with col3:
            filter_max_price = st.number_input("Max Asking Price ($)", min_value=0.0, step=10000.0)

    # Apply filters
    filters = {}
    if filter_industry:
        filters["industry"] = filter_industry
    if filter_min_revenue > 0:
        filters["min_revenue"] = filter_min_revenue
    if filter_max_price > 0:
        filters["max_price"] = filter_max_price

    data = get_businesses(filters)
    if data and data.get("businesses"):
        businesses = data["businesses"]
        st.info(f"Found {len(businesses)} businesses")

        # Display as cards
        for b in businesses:
            with st.expander(f"{b['name']} - {format_currency(b.get('asking_price'))}"):
                col1, col2 = st.columns(2)

                with col1:
                    st.markdown("**Basic Information**")
                    st.write(f"**Industry:** {b.get('industry', 'N/A')}")
                    st.write(f"**Location:** {b.get('location', 'N/A')}")
                    st.write(f"**Description:** {b.get('description', 'N/A')}")

                with col2:
                    fm = b.get("financial_metrics") or {}
                    bd = b.get("business_details") or {}

                    st.markdown("**Financials**")
                    st.write(f"**Annual Revenue:** {format_currency(fm.get('annual_revenue'))}")
                    st.write(f"**EBITDA:** {format_currency(fm.get('ebitda'))}")
                    st.write(f"**Profit Margin:** {format_percentage(fm.get('profit_margin'))}")

                    st.markdown("**Details**")
                    st.write(f"**Employees:** {bd.get('employees_count', 'N/A')}")
                    st.write(f"**Years in Business:** {bd.get('years_in_business', 'N/A')}")
    else:
        st.info("No businesses found matching your filters")

# Compare Businesses page
elif page == "Compare Businesses":
    st.header("Compare Businesses")

    data = get_businesses()
    if data and data.get("businesses"):
        businesses = data["businesses"]

        # Select businesses to compare
        business_options = {f"{b['name']} (ID: {b['id']})": b['id'] for b in businesses}
        selected = st.multiselect(
            "Select businesses to compare (2-5)",
            options=list(business_options.keys()),
            max_selections=5
        )

        if len(selected) >= 2:
            selected_ids = [business_options[s] for s in selected]
            comparison_data = compare_businesses(selected_ids)

            if comparison_data:
                # Create comparison DataFrame
                df_data = []
                for b in comparison_data:
                    df_data.append({
                        "Name": b["name"],
                        "Industry": b.get("industry", "N/A"),
                        "Asking Price": format_currency(b.get("asking_price")),
                        "Annual Revenue": format_currency(b.get("annual_revenue")),
                        "EBITDA": format_currency(b.get("ebitda")),
                        "Profit Margin": format_percentage(b.get("profit_margin")),
                        "Employees": b.get("employees", "N/A"),
                        "Years": b.get("years_in_business", "N/A")
                    })

                df = pd.DataFrame(df_data)
                st.dataframe(df, use_container_width=True)

                # Highlight best values
                st.subheader("Quick Insights")
                col1, col2, col3 = st.columns(3)

                with col1:
                    highest_margin = max(comparison_data, key=lambda x: x.get("profit_margin") or 0)
                    st.metric(
                        "Highest Profit Margin",
                        highest_margin["name"],
                        format_percentage(highest_margin.get("profit_margin"))
                    )

                with col2:
                    highest_revenue = max(comparison_data, key=lambda x: x.get("annual_revenue") or 0)
                    st.metric(
                        "Highest Revenue",
                        highest_revenue["name"],
                        format_currency(highest_revenue.get("annual_revenue"))
                    )

                with col3:
                    lowest_price = min(comparison_data, key=lambda x: x.get("asking_price") or float('inf'))
                    st.metric(
                        "Lowest Asking Price",
                        lowest_price["name"],
                        format_currency(lowest_price.get("asking_price"))
                    )
        elif len(selected) == 1:
            st.info("Select at least 2 businesses to compare")
    else:
        st.info("No businesses available for comparison")

# Footer
st.markdown("---")
st.markdown("**Business Acquisition Assistant** - Phase 1 MVP | Powered by AI (Ollama, OpenAI) and FastAPI")

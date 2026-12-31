
import streamlit as st
import requests
import urllib.parse
import time

# =====================================================
# PAGE CONFIGURATION
# =====================================================

st.set_page_config(
    page_title="BookVerse | Book Recommendation System",
    page_icon="📚",
    layout="wide",
    initial_sidebar_state="expanded"
)

# =====================================================
# API CONFIGURATION
# =====================================================

API_BASE_URL = "https://bookverse-book-recommendation-system-zcor.onrender.com" or "http://127.0.0.1:8000"

# =====================================================
# CUSTOM CSS
# =====================================================


def load_css():

    st.markdown("""
    <style>

    /* MAIN BACKGROUND */
    .stApp {
        background: #F8FAFC;
        color: #172033;
    }

    #MainMenu, footer, header {
        visibility: hidden;
    }

    .main .block-container {
        padding-top: 2rem;
        padding-bottom: 3rem;
        max-width: 1450px;
    }

    /* SIDEBAR */
    [data-testid="stSidebar"] {
        background-color: #FFFFFF;
        border-right: 1px solid #E5E7EB;
    }

    [data-testid="stSidebar"] h1 {
        color: #6C63FF;
        font-size: 27px;
        font-weight: 800;
    }

    [data-testid="stSidebar"] p {
        color: #64748B;
    }

    /* HEADINGS */
    .main-title {
        font-size: 36px;
        font-weight: 800;
        color: #172033;
        margin-bottom: 8px;
    }

    .subtitle {
        color: #64748B;
        font-size: 16px;
        margin-bottom: 25px;
    }

    .section-title {
        font-size: 24px;
        font-weight: 750;
        color: #172033;
        margin-top: 25px;
        margin-bottom: 18px;
    }

    /* BOOK INFORMATION */
    .book-title {
        font-size: 15px;
        font-weight: 700;
        color: #172033;
        margin-top: 10px;
        min-height: 42px;
    }

    .book-author {
        font-size: 13px;
        color: #64748B;
    }

    .book-rating {
        font-size: 13px;
        color: #D69E00;
        font-weight: 600;
    }

    /* CARDS */
    [data-testid="stVerticalBlockBorderWrapper"] {
        background: #FFFFFF;
        border: 1px solid #E5E7EB;
        border-radius: 13px;
        box-shadow: 0 3px 12px rgba(15, 23, 42, 0.04);
        transition: 0.2s ease;
    }

    [data-testid="stVerticalBlockBorderWrapper"]:hover {
        border-color: #A5A0FF;
        box-shadow: 0 5px 18px rgba(108, 99, 255, 0.10);
    }

    /* BUTTONS */
    div.stButton > button {
        background-color: #6C63FF;
        color: white;
        border: none;
        border-radius: 8px;
        font-weight: 600;
        padding: 8px 15px;
        transition: 0.2s ease;
    }

    div.stButton > button:hover {
        background-color: #554AE8;
        color: white;
        border: none;
    }

    /* INPUTS */
    div[data-baseweb="input"] > div,
    div[data-baseweb="select"] > div {
        background-color: #FFFFFF;
        border: 1px solid #DCE1EA;
        border-radius: 9px;
    }

    div[data-baseweb="input"] input {
        color: #172033;
    }

    /* TEXT */
    .stMarkdown, .stMarkdown p {
        color: #334155;
    }

    /* METRICS */
    [data-testid="stMetric"] {
        background: black;
        border: 1px solid #E5E7EB;
        padding: 15px;
        border-radius: 10px;
    }

    /* DIVIDER */
    hr {
        border-color: #E5E7EB;
    }

    /* IMAGE */
    [data-testid="stImage"] img {
        border-radius: 9px;
        object-fit: cover;
    }

    </style>
    """, unsafe_allow_html=True)


load_css()



# =====================================================
# API FUNCTIONS
# =====================================================

def api_get(endpoint, params=None):

    try:

        response = requests.get(
            f"{API_BASE_URL}{endpoint}",
            params=params,
            timeout=60
        )

        response.raise_for_status()

        return response.json()

    except requests.exceptions.ConnectionError:

        st.error(
            "Cannot connect to FastAPI. "
            "Please start your backend server."
        )

    except requests.exceptions.Timeout:

        st.error("Request timed out. Please try again.")

    except requests.exceptions.HTTPError:

        try:
            error = response.json().get("detail", response.text)
        except Exception:
            error = response.text

        st.error(f"API Error: {error}")

    except Exception as e:

        st.error(f"Something went wrong: {e}")

    return None


# =====================================================
# API: BACKEND HEALTH
# =====================================================

def check_backend():
    for attempt in range(3):

        try:

            response = requests.get(
                f"{API_BASE_URL}/health",
                timeout=30
            )

            if response.status_code == 200:
                return True

        except Exception:
            pass

        time.sleep(2)

    return False

    # try:

    #     response = requests.get(
    #         f"{API_BASE_URL}/health",
    #         timeout=30
    #     )

    #     return response.status_code == 200

    # except Exception:

    #     return False


# =====================================================
# API: HOME BOOKS
# =====================================================

def get_home_books(category="popular", limit=24):

    return api_get(
        "/home",
        params={
            "category": category,
            "limit": limit
        }
    )


# =====================================================
# API: OPENLIBRARY SEARCH
# =====================================================

def search_books(query, page=1):

    return api_get(
        "/oplib/search",
        params={
            "query": query,
            "page": page
        }
    )


# =====================================================
# API: BOOK DETAILS
# =====================================================

def get_book_details(title, author):

    encoded_title = urllib.parse.quote(title, safe="")
    encoded_author = urllib.parse.quote(author, safe="")
    print("encoded_title", encoded_title)
    print("encoded_author", encoded_author)
    return api_get(
        f"/book/title/{encoded_title}/authorname/{encoded_author}"
    )


# =====================================================
# API: TF-IDF RECOMMENDATIONS
# =====================================================

def get_tfidf_recommendations(title, top_n=10):

    return api_get(
        "/recommend/tfidf",
        params={
            "title": title,
            "top_n": top_n
        }
    )


# =====================================================
# BOOK CARD
# =====================================================
def open_book(title, author):
    st.session_state.selected_title = title
    st.session_state.selected_author = author
    st.session_state.page = "Book Details"

def display_book_card(book, index, show_rating=True):

    title = book.get("title", "Unknown Title")

    author = book.get("author") or "Unknown Author"

    cover = book.get("cover_url")

    rating = book.get("avg_rating")

    with st.container(border=True):

        if cover:

            st.image(
                cover,
                width='stretch'
            )

        else:

            st.markdown(
                "📖 **No Cover Available**"
            )

        st.markdown(
            f"<div class='book-title'>{title}</div>",
            unsafe_allow_html=True
        )

        st.markdown(
            f"<div class='book-author'>{author}</div>",
            unsafe_allow_html=True
        )

        if show_rating and rating is not None:

            st.markdown(
                f"<div class='book-rating'>⭐ {rating}</div>",
                unsafe_allow_html=True
            )

        st.button(
            "View Details",
            key=f"book_{index}_{title}",
            on_click= open_book,
            args= (title, author),
        )

            # st.session_state.selected_title = title
            # st.session_state.selected_author = author
            # st.session_state.paged = "Book Details"

            # st.rerun()


# =====================================================
# BOOK GRID
# =====================================================

def display_books(books, columns=6):

    if not books:

        st.info("No books found.")

        return

    for start in range(0, len(books), columns):

        cols = st.columns(columns)

        for col, book in zip(
            cols,
            books[start:start + columns]
        ):

            with col:

                display_book_card(
                    book,
                    start + books[start:start + columns].index(book)
                )


# =====================================================
# SIDEBAR
# =====================================================

st.sidebar.markdown("# 📚 BookVerse")

st.sidebar.caption("Discover your next favourite book")

st.sidebar.divider()

page = st.sidebar.radio(
    "Navigation",
    [
        "Home",
        "Search Books",
        "Book Details"
    ],
    key="page"
)

st.sidebar.divider()
with st.sidebar:
    with st.spinner("Waking up server, first load may take ~1 minute..."):
        connected = check_backend()

        if connected:
            st.success("Backend Connected")
        else:
            st.error("Backend Disconnected")

# if check_backend():

#     st.sidebar.success("Backend Connected")

# else:

#     st.sidebar.error("Backend Disconnected")

st.sidebar.caption(
    "Powered by FastAPI + TF-IDF + OpenLibrary"
)


# =====================================================
# HOME PAGE
# =====================================================


if page == "Home":

    st.markdown("""
        <div class="main-title">
            Find Your Next Favourite Book 📚
        </div>

        <div class="subtitle">
            Explore new stories, discover popular reads,
            and find books that match your interests.
        </div>
    """, unsafe_allow_html=True)

    st.markdown("""
        <div style="
            background: linear-gradient(120deg, #EEEAFE, #F0F7FF);
            padding: 28px;
            border-radius: 16px;
            border: 1px solid #E0DDFB;
            margin-bottom: 25px;
        ">
            <h2 style="color:#29245B; margin:0;">
                Your next great read starts here.
            </h2>
            <p style="color:#64748B; margin-top:8px;">
                Search books and explore personalised
                book discovery through similarity-based recommendations.
            </p>
        </div>
    """, unsafe_allow_html=True)

    category = st.selectbox(
        "Choose a collection",
        ["popular", "top_rated", "trending"],
        format_func=lambda x: x.replace("_", " ").title()
    )

    limit = st.slider(
        "Number of books",
        min_value=6,
        max_value=48,
        value=24,
        step=6
    )

    if st.button("Load Books"):

        st.session_state.home_category = category
        st.session_state.home_limit = limit

    selected_category = st.session_state.get(
        "home_category",
        category
    )
    selected_limit = st.session_state.get(
        "home_limit",
        limit
    )

    books = get_home_books(
        selected_category,
        selected_limit
    )

    if books:
        st.markdown(
            f"<div class='section-title'>{selected_category.replace('_', ' ').title()} Books</div>",
            unsafe_allow_html=True
        )

        display_books(books, columns=6)


# =====================================================
# SEARCH BOOKS PAGE
# =====================================================

elif page == "Search Books":

    st.markdown(
        "<div class='main-title'>Search Books 🔍</div>",
        unsafe_allow_html=True
    )

    st.markdown(
        "<div class='subtitle'>Find books using OpenLibrary.</div>",
        unsafe_allow_html=True
    )

    query = st.text_input(
        "Enter book title or keyword",
        placeholder="Example: Harry Potter"
    )

    page_number = st.number_input(
        "Search page",
        min_value=1,
        max_value=10,
        value=1
    )

    if st.button("Search Books", width='stretch'):

        if query.strip():

            with st.spinner("Searching books..."):

                result = search_books(
                    query.strip(),
                    int(page_number)
                )

            if result:

                docs = result.get("docs", [])

                if not docs:

                    st.warning("No books found.")

                else:

                    st.success(
                        f"Found {len(docs)} search results."
                    )

                    books = []

                    for item in docs:

                        authors = item.get(
                            "author_name",
                            []
                        )

                        covers = item.get("cover_i")

                        cover_url = (
                            f"https://covers.openlibrary.org/b/id/{covers}-L.jpg"
                            if covers else None
                        )

                        books.append({

                            "title": item.get(
                                "title",
                                "Unknown Title"
                            ),

                            "author": (
                                authors[0]
                                if authors else "Unknown Author"
                            ),

                            "cover_url": cover_url,

                            "first_publish_year": item.get(
                                "first_publish_year"
                            )

                        })

                    display_books(
                        books,
                        columns=5,
                    )

        else:

            st.warning("Please enter a book name.")


# =====================================================
# BOOK DETAILS PAGE
# =====================================================

elif page == "Book Details":

    st.markdown(
        "<div class='main-title'>Book Information 📖</div>",
        unsafe_allow_html=True
    )

    title = st.session_state.get(
        "selected_title",
        ""
    )

    author = st.session_state.get(
        "selected_author",
        ""
    )

    print("title", title)
    print("author", author)

    if not title or not author:

        st.info(
            "Please select a book from the Home page."
        )

    else:

        with st.spinner("Loading book information..."):

            details = get_book_details(
                title,
                author
            )

        if details:

            col1, col2 = st.columns(
                [1, 2]
            )

            with col1:

                cover = details.get("cover_url")

                if cover:

                    st.image(
                        cover,
                        use_container_width=True
                    )

                else:

                    st.info("Book cover unavailable.")

            with col2:

                st.markdown(
                    f"## {details.get('title', title)}"
                )

                st.markdown(
                    f"**Author:** {details.get('author', author)}"
                )

                st.markdown(
                    f"**Publication Year:** "
                    f"{details.get('first_publish_year') or 'Not available'}"
                )

                st.markdown(
                    f"**Genre:** "
                    f"{details.get('genres') or 'Not available'}"
                )

                st.divider()

                st.markdown("### Description")

                st.write(
                    details.get(
                        "description",
                        "Description not available."
                    )
                )

            st.divider()

            # Similar books

            st.markdown(
                "<div class='section-title'>You May Also Like ✨</div>",
                unsafe_allow_html=True
            )

            top_n = st.slider(
                "Number of recommendations",
                min_value=5,
                max_value=20,
                value=10
            )

            if st.button("Find Similar Books"):

                with st.spinner(
                    "Finding similar books using TF-IDF..."
                ):

                    recommendations = get_tfidf_recommendations(
                        details.get("title", title),
                        top_n
                    )

                if recommendations:

                    st.session_state.recommendations = recommendations

                else:
                    st.info('No recommendation available for this book.')

            recommendations = st.session_state.get(
                "recommendations",
                []
            )

            if recommendations:

                for start in range(
                    0,
                    len(recommendations),
                    5
                ):

                    cols = st.columns(5)

                    for col, book in zip(
                        cols,
                        recommendations[start:start + 5]
                    ):

                        with col:

                            with st.container(border=True):

                                st.markdown(
                                    f"**{book.get('title')}**"
                                )

                                score = book.get(
                                    "score",
                                    0
                                )

                                st.metric(
                                    "Similarity",
                                    f"{score:.2%}"
                                )

                                if st.button(
                                    "View",
                                    key=f"rec_{start}_{book.get('title')}"
                                ):

                                    st.session_state.selected_title = book.get(
                                        "title"
                                    )

                                    st.session_state.selected_author = author

                                    st.session_state.recommendations = []

                                    st.rerun()
             
        else:

            st.warning(
                "Could not load book details. "
                "Make sure the book exists in your backend dataset."
            )

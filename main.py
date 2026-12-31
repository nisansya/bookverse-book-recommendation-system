from fastapi import FastAPI, HTTPException, Query
from pydantic import BaseModel
from fastapi.middleware.cors import CORSMiddleware
import os, re
import pandas as pd
from typing import Optional, List, Dict, Any, Tuple
import httpx2
import pickle
import asyncio
from sklearn.metrics.pairwise import cosine_similarity

app= FastAPI()

openlibrary_base= 'https://openlibrary.org/'
openlibrary_img= 'https://covers.openlibrary.org/b/id/'

app.add_middleware(
    CORSMiddleware,
    allow_credentials= True,
    allow_origins= ["*"],
    allow_methods= ["*"],
    allow_headers= ["*"],
)
BASE_DIR= os.path.dirname(os.path.abspath(__file__))

DF_PATH= os.path.join(BASE_DIR, 'modals/df.pkl')

INDICES_PATH= os.path.join(BASE_DIR, 'modals/indices.pkl')

TFIDF_MATRIX_PATH= os.path.join(BASE_DIR, 'modals/tfidf_matrix.pkl')

TFIDF_PATH= os.path.join(BASE_DIR, 'modals/tfidf.pkl')

df: Optional[pd.DataFrame]= None
indices_obj: Any= None
tfidf_matrix: Any = None
tfidf_obj: Any= None

class OPLIBBOOKCARD(BaseModel):
    title: str
    author: Optional[str]= None
    cover_url: Optional[str]= None
    # first_publish_year: Optional[int]= None
    avg_rating: Optional[float]= None

class OPLIBBOOKDETAILS(BaseModel):
    title: str
    author: Optional[str]= None
    description: Optional[str] = None
    first_publish_year: Optional[int]= None
    cover_url: Optional[str]= None
    genres: Optional[str]= None
    avg_rating: Optional[float]= None
    num_rating: Optional[int]= None


class TFIDFRECITEM(BaseModel):
    title: str
    score: float
    oplib: Optional[OPLIBBOOKCARD]= None

class SearchBundleRequest(BaseModel):
    query: str
    book_details: OPLIBBOOKDETAILS
    tfidf_recom: List[TFIDFRECITEM]
    genre_recom: List[OPLIBBOOKCARD]

# def title_handle(title: str)->str:
#     return str(title).strip().lower()

def title_handle(title: str) -> str:
    t = title.strip().lower()
    t = t.replace("’", "'").replace("‘", "'")
    t = t.replace("“", '"').replace("”", '"')
    t = re.sub(r"\(.*?\)", "", t)
    t = re.sub(r"\s+", " ", t)
    return t.strip()

def normalize_author(name):
    return ''.join(ch for ch in str(name).lower() if ch.isalnum())

def make_img_url(cover_i: Optional[int])->Optional[str]:
    if not cover_i:
        return None
    return f'{openlibrary_img}{cover_i}-L.jpg'

async def openlibrary_get(path:str, params: Dict[str, Any])-> Dict[str, Any]:
    headers= {'User-Agent': "BookRecommender/1.0 (your-email@example.com)"}
    try:
        async with httpx2.AsyncClient(timeout= 20) as Client:
            r= await Client.get(f'{openlibrary_base}{path}', params= params, headers= headers)

    except httpx2.RequestError as e:
        # raise HTTPException(
        #     status_code= 502,
        #     detail=f"OpenLibrary request error: {type(e).__name__} | {repr(e)}",
        # )
        # except httpx2.RequestError as e:
        print("OPENLIBRARY REQUEST ERROR:", type(e).__name__, repr(e))
        return {"docs": []}

    # if r.status_code!= 200:
    #     raise HTTPException(
    #         status_code= 502, detail= f"OpenLibrary error {r.status_code}: {r.text}"
    #     )

    if r.status_code != 200:
        print("OPENLIBRARY STATUS:", r.status_code, r.text[:200])
        return {"docs": []}


    return r.json()

def build_title_to_idx_map(indices: Any)-> Dict[str, int]:
    TITLE_TO_IDX: Dict[str, int]= {}

    if isinstance(indices, dict):
        for key, value in indices.items():
            TITLE_TO_IDX[title_handle(key)]= int(value)

    try:
        for key, value in indices.items():
            TITLE_TO_IDX[title_handle(key)]= int(value)
        return TITLE_TO_IDX

    except Exception:
        raise RuntimeError(
            "indices.pkl must be dict or pandas Series-like (with .items())"
        )
    
cover_cache= {}
async def get_book_cover(title: str, author: str) -> Optional[str]:
    key= f'{title} | {author}'.lower()
    if key in cover_cache:
        return cover_cache[key]
    
    data= await openlibrary_get('/search.json', {
        'title': title,
        'author': author,
        'limit': 1,
        'fields': "cover_i , title, author_name"
    })

    docs= data.get("docs", [])
    cover_url= None
    if docs:
        cover_url= make_img_url(
            docs[0].get('cover_i')
        )

    cover_cache[key]= cover_url
    return cover_url


async def books_card_from_rows(rows)-> List[OPLIBBOOKCARD]:
    rows_list= [row for _, row in rows.iterrows()]
    covers= await asyncio.gather(*[
        get_book_cover(row['clean_title'], row['Author'])
        for row in rows_list
    ])
    print(covers)

    out: List[OPLIBBOOKCARD]= []
   
    for row, cover_url in zip(rows_list, covers):
        out.append(
            OPLIBBOOKCARD(
                title= row['clean_title'],
                author= row['Author'],
                cover_url= cover_url,
                avg_rating= row['Avg_Rating']
            )
        )
    return out

async def oplib_search_books(query: str, page: int=1)-> Dict[str, Any]:
    return await openlibrary_get(
        '/search.json',
        {
            "q": query,
            "page": page,
            "limit": 20,
            "fields": "key, title, author_name, cover_i, first_publish_year"
        }
    )

async def oplib_search_first(query: str)-> Optional[dict]:
    data= await oplib_search_books(query= query, page= 1)
    results= data.get('docs', [])
    return results[0] if results else None


async def get_book_details(title:str, Author:str)-> OPLIBBOOKDETAILS:
    # matched= df[(df['clean_title'].str.lower()== title.strip().lower()) & (df['Author'].str.strip().str.lower()== Author.strip().lower())]
    print("TITLE:", repr(title.strip().lower()))
    print("AUTHOR:", repr(normalize_author(Author)))
    print(df[df['clean_title'].str.contains('harry potter', na=False)]['clean_title'].tolist())
    matched= df[(df['clean_title'].str.lower()== title.strip().lower()) & (df['Author'].apply(normalize_author) == normalize_author(Author))]
    if matched.empty:
    #     raise HTTPException(status_code= 404, detail= "Book not found in dataset")
        data= await oplib_search_books(f"{title} {Author}")
        docs= data.get("docs", [])
        doc= docs[0] if docs else {}
        authors = doc.get('author_name') or []
        return OPLIBBOOKDETAILS(
            title= doc.get('title') or title,
            author= ', '.join(authors) if authors else Author,
            description= 'Not Found' ,
            first_publish_year= doc.get('first_publish_year'),
            cover_url= make_img_url(doc.get('cover_i')),
            genres= 'Not Found',
            avg_rating= None,
            num_ratings= None   
        )

    row= matched.iloc[0]

    data= await oplib_search_books(f"{title} {Author}")
    docs= data.get("docs", [])
    doc= docs[0] if docs else {}

    return OPLIBBOOKDETAILS(
        title= row['Book'],
        author= row['Author'],
        description= row['Description'],
        first_publish_year= doc.get('first_publish_year'),
        cover_url= make_img_url(doc.get('cover_i')),
        genres= row['Genres'],
        avg_rating= row['Avg_Rating'],
        num_ratings= row['Num_Ratings']     
    )

def get_local_idx_by_title(query_title:str)-> int:
    global TITLE_TO_IDX
    if TITLE_TO_IDX is None:
        raise HTTPException(status_code= 500, detail= "TF-IDF index map not initialized")

    key= title_handle(query_title)

    if key in TITLE_TO_IDX:
        return int(TITLE_TO_IDX[key])

    raise HTTPException(status_code=404, detail=f"Book not found: {query_title}")

def tfidf_recommend_titles(title: str, top_n: int= 10) -> List[Tuple[str, float]]:
    global df, tfidf_matrix
    if df is None or tfidf_matrix is None:
        raise HTTPException(status_code=500, detail="TF-IDF resources not loaded")

    try:
        idx= get_local_idx_by_title(title)
    except HTTPException:
        return []
    
    print("IDX:", idx, type(idx))
    print("SHAPE:", tfidf_matrix.shape, "DF:", len(df))
    scores= cosine_similarity(tfidf_matrix[idx], tfidf_matrix).flatten()
    sim_idxs= scores.argsort()[::-1][1:top_n+1]
    print('similarity index', sim_idxs)

    out: List[Tuple[str, float]]= []
    for i in sim_idxs:
        try:
            title_i= str(df.iloc[int(i)]['Book'])
            score_i= float(scores[int(i)])

        except Exception:
            continue

        out.append((title_i, score_i))
    print("out", out)
    return out

async def attach_oplib_card_by_title(title:str) -> Optional[OPLIBBOOKCARD]:
    matched= df[(df['clean_title']== title.strip().lower())]
    try: 
        t= await oplib_search_first(title)
        if not t:
            return None
        return OPLIBBOOKCARD(
            title=t.get("title") or title,
            author= t.get('author_name'),
            poster_url=make_img_url(t.get("poster_path")),
            # first_publish_year=t.get("first_publish_year"),
            avg_rating=matched['Avg_Rating'], 
        )
    except Exception:
        return None


@app.on_event("startup")
def load_pickle():
    global df, indices_obj, tfidf_obj, tfidf_matrix, TITLE_TO_IDX

    # load df
    with open(DF_PATH, 'rb') as f:
        df= pickle.load(f)

    # load indices
    with open(INDICES_PATH, 'rb') as f:
        indices_obj= pickle.load(f)

    # Load tfidf vectorizer (optional, not used directly here)
    with open(TFIDF_PATH, 'rb') as f:
        tfidf_obj= pickle.load(f)

    with open(TFIDF_MATRIX_PATH, 'rb') as f:
        tfidf_matrix= pickle.load(f)

    TITLE_TO_IDX= build_title_to_idx_map(indices_obj)

    # if df is None or "title" not in df.columns:
    #     raise RuntimeError("df.pkl must contain a DataFrame with a 'title' column")

@app.get('/health')
async def health():
    return {'status': 'ok'}

@app.get('/home', response_model= List[OPLIBBOOKCARD])
async def home(
    category: str= Query("popular"),
    limit: int= Query(24, ge=1, le=50)
):
    try:
        if category== 'popular':
            rows= df.sort_values('Num_Ratings', ascending= False).head(limit)

        elif category== 'top_rated':
            rows= df[df['Num_Ratings']>=1000].sort_values('Avg_Rating', ascending= False).head(limit)

        elif category== 'trending':
            rows= df.sort_values(['Num_Ratings', 'Avg_Rating'], ascending= False).head(limit)

        else:
            raise HTTPException(
                status_code=400, detail='invalid category'
            )

        return await books_card_from_rows(rows)

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Home route failed: {e}")

@app.get("/oplib/search")
async def oplib_search(
    query: str= Query(..., min_length=1),
    page: int= Query(1, ge=1, le=10),
):
    return await oplib_search_books(query= query, page= page) 

@app.get("/book/title/{title}/authorname/{author_name}", response_model=OPLIBBOOKDETAILS)
async def book_detail_route(title: str, author_name: str):
    title= title_handle(title)
    return await get_book_details(title, author_name)

@app.get('/recommend/tfidf')
def recommend_tfidf(
    title: str= Query(..., min_length= 1),
    top_n: int= Query(10, ge=1, le=50),
):
    recos= tfidf_recommend_titles(title, top_n= top_n)
    return [{'title': t, 'score': s} for t,s in recos] 

@app.get('/book/search', response_model= SearchBundleRequest)
async def search_bundle(
    query: str= Query(..., min_length=1),
    tfidf_top_n:int= Query(12, ge=1, le=30),
):
    best= await oplib_search_first(query)
    print(best)
    if not best:
        raise HTTPException(
            status_code= 404,
            detail=f'No TMDB movie found for query'
        )

    oplib_title= str(best['title'])
    oplib_author= str(best['author_name'])
    details= await get_book_details(oplib_title, oplib_author)

    tfidf_items: List[TFIDFRECITEM]= []

    recs: List[Tuple[str, float]]= []
    try:
        recs= tfidf_recommend_titles(details.title, top_n= tfidf_top_n)
    except Exception:
        try:
            recs= tfidf_recommend_titles(query, top_n= tfidf_top_n)

        except Exception:
            recs= []

    for title, score in recs:
        card= await attach_oplib_card_by_title(title)
        tfidf_items.append(TFIDFRECITEM(title=title, score=score, tmdb=card))
    
    return SearchBundleRequest(
    query=query,
    movie_details=details,
    tfidf_recommendations=tfidf_items,
    )
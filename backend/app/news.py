"""3.3 News API: headline, publisher, author, date and link. Open to visitors."""
from typing import Optional

from fastapi import APIRouter
from sqlalchemy import select

from app.auth import Db
from app.conflict_models import Country
from app.news_models import Article

router = APIRouter(prefix="/api/v1", tags=["news"])


@router.get("/news")
def list_news(
    db: Db,
    conflict_id: Optional[str] = None,
    country: Optional[str] = None,
    publisher: Optional[str] = None,
):
    """Newest first. The filters can be combined."""
    query = select(Article).order_by(Article.published_on.desc(), Article.id)
    if conflict_id:
        query = query.where(Article.conflict_id == conflict_id)
    if country:
        query = query.where(Article.countries.any(Country.iso3 == country.upper()))
    if publisher:
        query = query.where(Article.publisher == publisher)
    return [
        {
            "id": article.id,
            "conflict_id": article.conflict_id,
            "headline": article.headline,
            "publisher": article.publisher,
            "author": article.author,
            "published_on": article.published_on,
            "url": article.url,
            "countries": sorted(country.iso3 for country in article.countries),
        }
        for article in db.scalars(query)
    ]
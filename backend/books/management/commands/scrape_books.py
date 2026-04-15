from django.core.management.base import BaseCommand

from books.scraper import scrape_books


class Command(BaseCommand):
    help = "Scrape books.toscrape.com and upsert results into the Book table."

    def add_arguments(self, parser):
        parser.add_argument(
            "--limit",
            type=int,
            default=None,
            help="Max books to scrape (default: all, ~1000 books).",
        )

    def handle(self, *args, **opts):
        limit = opts["limit"]
        target = f"{limit} books" if limit else "all books"
        self.stdout.write(f"Scraping {target} from books.toscrape.com ...")

        result = scrape_books(limit=limit)

        self.stdout.write(
            self.style.SUCCESS(
                f"Done. created={result['created']}  updated={result['updated']}  total={result['total']}"
            )
        )

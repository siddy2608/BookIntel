from django.core.management.base import BaseCommand

from books.rag import index_all_books


class Command(BaseCommand):
    help = "Chunk + embed + index every Book into ChromaDB."

    def handle(self, *args, **opts):
        self.stdout.write("Reindexing all books into ChromaDB ...")
        result = index_all_books()
        self.stdout.write(
            self.style.SUCCESS(
                f"Done. books_indexed={result['books_indexed']}  chunks={result['chunks']}"
            )
        )

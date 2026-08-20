# tests/conftest.py
import pytest

@pytest.fixture
def sample_catalogue_html():
    return """
    <html>
      <body>
        <article class="product_pod">
          <h3><a href="catalogue/a-light-in-the-attic_1000/index.html" title="A Light in the Attic">A Light in the Attic</a></h3>
        </article>
        <article class="product_pod">
          <h3><a href="catalogue/tipping-the-velvet_999/index.html" title="Tipping the Velvet">Tipping the Velvet</a></h3>
        </article>
      </body>
    </html>
    """

@pytest.fixture
def sample_book_html():
    return """
    <html>
      <body>
        <ul class="breadcrumb">
          <li><a href="index.html">Home</a></li>
          <li><a href="category/books_1/index.html">Books</a></li>
          <li><a href="category/books/poetry_23/index.html">Poetry</a></li>
          <li class="active">A Light in the Attic</li>
        </ul>
        <div class="product_main">
          <h1>A Light in the Attic</h1>
          <p class="price_color">£51.77</p>
          <p class="star-rating Three"></p>
        </div>
        <div id="product_description" class="sub-header">
          <h2>Product Description</h2>
        </div>
        <p>It's hard to describe this book...</p>
        <table class="table table-striped">
          <tr><th>UPC</th><td>a897fe39b1053632</td></tr>
          <tr><th>Availability</th><td>In stock (22 available)</td></tr>
        </table>
      </body>
    </html>
    """
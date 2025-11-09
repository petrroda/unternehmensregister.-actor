from __future__ import annotations
from apify import Actor
from bs4 import BeautifulSoup

from crawlee.crawlers import PlaywrightCrawler, PlaywrightCrawlingContext

table_rows = []


async def parse_search_result_page(context: PlaywrightCrawlingContext) -> None:
    content = BeautifulSoup(await context.page.content(), 'lxml')
    table = content.find('table', {'data-testid': 'searchResultTable'})
    if table:
        rows = table.find_all('tr')  # Skip header row
        for row in rows:
            if row['data-testid'] == 'companyHeader':
                table_rows.append(row)
    else:
        context.log.info('No results found.')

    # Load and process next page if available
    nextPage = context.page.locator('data-testid=nextPageBtn').first
    if nextPage.is_enabled():
        context.log.info('Navigating to next page of results...')
        await nextPage.click()
        await context.page.wait_for_load_state('load')
        await parse_search_result_page(context)


async def main() -> None:
    """Define a main entry point for the Apify Actor.

    This coroutine is executed using `asyncio.run()`, so it must remain an asynchronous function for proper execution.
    Asynchronous execution is required for communication with Apify platform, and it also enhances performance in
    the field of web scraping significantly.
    """

    crawler = PlaywrightCrawler()

    async with Actor:
        actor_input = await Actor.get_input() or {}
        company_name = actor_input.get('company_name', 'Company Name')

        crawler.run(['https://www.unternehmensregister.de/de'])

    @crawler.router.default_handler
    async def default_handler(context: PlaywrightCrawlingContext) -> None:
        # This is a fallback route which will handle the start URL.
        context.log.info(
            f'default_handler is processing {context.request.url}')

        await context.page.locator('id=quick_search:company_name').fill(company_name)
        await context.page.get_by_text('Suchen').click()
        await context.page.wait_for_load_state('load')

        await parse_search_result_page(context)

        print(table_rows)

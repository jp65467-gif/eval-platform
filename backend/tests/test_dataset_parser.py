from app.services.datasets.parser import DatasetParserService


def test_parse_csv_dataset() -> None:
    parser = DatasetParserService()
    payload = b'input,output,reference\nhello,hi there,ideal\n'
    parsed = parser.parse_bytes(filename='demo.csv', content=payload)
    assert parsed.source_format == 'csv'
    assert len(parsed.items) == 1
    assert parsed.items[0]['input'] == 'hello'
    assert parsed.items[0]['output'] == 'hi there'

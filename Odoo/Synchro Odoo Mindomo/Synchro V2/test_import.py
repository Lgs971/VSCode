# test_import.py

from mindomo_client import MindomoClient

m = MindomoClient()

result = m.import_opml("test.opml")

print(result)
print(type(result))
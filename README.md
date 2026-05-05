### Пример работы парсера

```text
[*] Starting Selenium parser: 1_get_info.py
[*] Opening: [https://brain.com.ua/](https://brain.com.ua/)
[+] Page loaded successfully.

[*] Waiting for search field...
[+] Search field found and visible.
[*] Keys sent: Apple iPhone 15 128GB Black
[*] Search button clicked.

[+] Search results container detected.
[*] Locating the product title link...
[+] Target found: Мобільний телефон Apple iPhone 15 128GB Black (MTP03)
[*] Navigated to: [https://brain.com.ua/ukr/...-p1044347.html](https://brain.com.ua/ukr/...-p1044347.html)

[*] Verifying product page...
[+] Verified: Container with data-name found.
[+] H1 Title: Мобільний телефон Apple iPhone 15 128GB Black (MTP03)
[+] Active price found: 32999

[*] Gathering specific data points via textContent...
[+] Extracted: Vendor: Apple, Articul: MTP03, Color: чорний
[+] Captured images: 3 unique links found.

[*] Saving to database braincomua_selenium...
[OK] New product saved: MTP03
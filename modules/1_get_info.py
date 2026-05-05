import time
from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from webdriver_manager.chrome import ChromeDriverManager
import pprint

# Importing our universal Django loader
from load_django import *
from parser_app.models import Product



def get_driver():
    """Configuring Chrome driver for WSL (Headless mode)."""
    chrome_options = Options()
    chrome_options.add_argument("--headless=new")
    chrome_options.add_argument("--window-size=1920,1080")
    chrome_options.add_argument("--no-sandbox")
    chrome_options.add_argument("--disable-dev-shm-usage")
    
    service = Service(ChromeDriverManager().install())
    driver = webdriver.Chrome(service=service, options=chrome_options)
    return driver

def run_parser():
    url = "https://brain.com.ua/"
    driver = get_driver()
    
    def get_text_safe(xpath, default=None):
        try:
            element = driver.find_element(By.XPATH, xpath)
            return element.text.strip()
        except:
            return default
    
    try:
        print(f"[*] Starting Selenium parser: 1_get_info.py")
        print(f"[*] Opening: {url}")
        
        driver.get(url)
        
        # Explicit wait: waiting for the header to be visible
        wait = WebDriverWait(driver, 10)
        wait.until(EC.presence_of_element_located((By.XPATH, "//header")))
        
        print("[+] Page loaded successfully.")
        
       # STEP 2: Interact with the search field
        # We use the specific class from the HTML snippet you provided
        search_xpath = "//div[contains(@class, 'header-bottom')]//input[@class='quick-search-input']"
        
        try:
            print("[*] Waiting for search field...")
            search_input = wait.until(EC.visibility_of_element_located((By.XPATH, search_xpath)))
            print("[+] Search field found and visible.")
        except Exception as e:
            # The most important part for debugging in Ubuntu/WSL
            driver.save_screenshot("search_error.png")
            print("[!] Timeout reached. Screenshot saved as 'search_error.png'")
            # Let's print what classes ARE present in header-bottom for analysis
            headers = driver.find_elements(By.XPATH, "//div[contains(@class, 'header')]")
            print(f"[*] Found {len(headers)} header-related divs.")
            raise e
        
        # Wait until the input is not just present, but interactable
        search_input = wait.until(EC.element_to_be_clickable((By.XPATH, search_xpath)))
        print("[*] Search field found.")

        # Type the product name
        # query = "Apple iPhone 15 128GB Black"  # You can change this to any product
        search_input.clear() # Good practice to clear before typing
        search_input.send_keys("Apple iPhone 15 128GB Black")
        print(f"[*] Keys sent.")

        button_xpath = "//input[@class='qsr-submit']"
        
        # We wait until the button is clickable (sometimes it appears with a delay)
        submit_button = wait.until(EC.element_to_be_clickable((By.XPATH, button_xpath)))
        submit_button.click()
        print("[*] Search button clicked.")
        # STEP 3: Wait for search results container to appear
        print("[*] Waiting for search results to load...")
        
        # We wait for the general grid container first to ensure page transition
        # Class 'view-grid' is usually the main container for search results
        wait.until(EC.presence_of_element_located((By.CLASS_NAME, "view-grid")))
        print("[+] Search results container detected.")

        # STEP 4: Target the link specifically via the product title text
        # We use a more direct path to the <a> tag that contains the name
        target_link_xpath = "(//div[contains(@class, 'product-wrapper')]//div[@class='br-pp-ipd-shown']//a)[1]"

        try:
            print("[*] Locating the product title link...")
            target_link = wait.until(EC.presence_of_element_located((By.XPATH, target_link_xpath)))
            
            # Using get_attribute('textContent') is more reliable in Headless mode than .text
            product_name = target_link.get_attribute("textContent").strip()
            print(f"[+] Target found: {product_name}")

            # Ensure we are clicking the right thing
            driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", target_link)
            time.sleep(1)

            # JS Click to bypass any overlays
            driver.execute_script("arguments[0].click();", target_link)
            print("[*] Click executed. Waiting for URL to change...")

            # Wait for URL to actually change from the search results URL
            wait.until(lambda d: d.current_url != url)
            print(f"[*] Navigated to: {driver.current_url}")

        except Exception as inner_e:
            driver.save_screenshot("navigation_error.png")
            print("[!] Navigation failed. Screenshot saved as 'navigation_error.png'")
            raise inner_e

        # STEP 5: Detailed page verification
        # We wait for the main product info container or the H1 title
        # STEP 5: Strict Content Verification
        query = "Apple iPhone 15 128GB Black"
        print(f"[*] Verifying if page belongs to: {query}")
        
        # We look for the main div where the 'data-name' attribute 
        # contains our search query string.
        container_xpath = f"//div[contains(@data-name, '{query}')]"
        
        try:
            # 1. Check for the metadata container with matching name
            wait.until(EC.presence_of_element_located((By.XPATH, container_xpath)))
            print(f"[+] Verified: Container with data-name containing '{query}' is present.")

            # 2. Extract text from the H1 title for final confirmation
            h1_xpath = "//h1[contains(@class, 'desktop-only-title')]"
            h1_element = driver.find_element(By.XPATH, h1_xpath)
            
            product_title_h1 = h1_element.text.strip()
            print(f"[+] H1 Title: {product_title_h1}")
            
            print("[*] Verification complete. We are on the correct product page.")

        except Exception as e:
            driver.save_screenshot("verification_mismatch.png")
            print(f"[!] Verification failed. The page might not match the query '{query}'.")
            print(f"[!] Check 'verification_mismatch.png'. Error: {e}")
            raise e
        # STEP 6: Extract price from the active block
        print("[*] Waiting for the active price block to be visible...")
        
        price_xpath = "//div[contains(@class, 'main-price-block')]//div[@class='price-wrapper']/span"

        try:
            price_element = wait.until(EC.visibility_of_element_located((By.XPATH, price_xpath)))
            
            raw_price = price_element.text.strip()
            price_value = "".join(raw_price.split())
            
            print(f"[+] Active price found: {price_value}")

        except Exception as e:
            print("[!] Price element not visible or not found.")
            driver.save_screenshot("price_visibility_error.png")
           
            blocks = driver.find_elements(By.XPATH, "//div[contains(@class, 'main-price-block')]")
            for i, block in enumerate(blocks):
                print(f"[*] Block {i} style: {block.get_attribute('style')}")
            raise e
        
       # STEP 7: Scrape characteristics with textContent
        print("[*] Scrolling to characteristics for rendering...")
        try:
            char_block = driver.find_element(By.ID, "br-characteristics")
            driver.execute_script("arguments[0].scrollIntoView();", char_block)
            time.sleep(1) # Даем полсекунды на прогрузку контента
        except:
            print("[!] Characteristics block not found by ID, continuing anyway...")

        print("[*] Gathering specific data points via textContent...")

        def get_content_safe(xpath, default="N/A"):
            try:
                # Ищем элемент и берем его содержимое через JS атрибут
                element = driver.find_element(By.XPATH, xpath)
                return element.get_attribute("textContent").strip()
            except:
                return default

        data_results = {
            'full_name': product_title_h1,
            'price_regular': price_value,
            # Используем уточненные пути с привязкой к тексту
            'vendor': get_content_safe("//div[span[contains(text(), 'Виробник')]]/span[2]"),
            'articul': get_content_safe("//div[span[contains(text(), 'Артикул')]]/span[2]"),
            'color': get_content_safe("//div[span[contains(text(), 'Колір')]]/span[2]"),
            'memory': get_content_safe("//div[span[contains(text(), 'пам')]][span[contains(text(), 'Вбудована')]]/span[2]"),
            'diagonal': get_content_safe("//div[span[contains(text(), 'Діагональ')]]/span[2]"),
            'resolution': get_content_safe("//div[span[contains(text(), 'Роздільна здатність')]]/span[2]"),
            'internal_code': get_content_safe("//div[@data-code]/@data-code", None), # Попробуем забрать напрямую из атрибута
        }

        # Если internal_code через XPath/@attr не сработал, берем через find_element
        if data_results['internal_code'] == None:
             try:
                 data_results['internal_code'] = driver.find_element(By.XPATH, "//div[@data-code]").get_attribute("data-code")
             except: pass

        # Собираем все отзывы (цифру)
        data_results['reviews_count'] = get_content_safe("//a[contains(@class, 'br-pr-v-i-reviews')]", "0")
        # Очищаем отзывы, оставляя только цифры
        data_results['reviews_count'] = "".join(filter(str.isdigit, data_results['reviews_count'])) or "0"

        # Обновляем all_specs (тоже через textContent)
        full_specs = {}
        spec_elements = driver.find_elements(By.XPATH, "//div[@class='br-pr-chr']//div[span[1] and span[2]]")
        for el in spec_elements:
            try:
                k = el.find_element(By.XPATH, "./span[1]").get_attribute("textContent").strip()
                v = el.find_element(By.XPATH, "./span[2]").get_attribute("textContent").strip()
                if k: full_specs[k] = " ".join(v.split())
            except: continue
        
        data_results['all_specs'] = full_specs

        print("\n" + "="*60)
        pprint.pprint(data_results, width=120, sort_dicts=False)
        print("="*60 + "\n")
        
        # STEP 8: Extracting images from the active slider
        print("[*] Accessing active image collection...")
        
        # Наш "бронебойный" XPath
        active_images_xpath = "//div[contains(@class, 'main-pictures-block')]//img"

        product_images = []
        
        # Ключевой момент: find_elements (plural) возвращает список
        elements = driver.find_elements(By.XPATH, active_images_xpath)

        if elements:
            print(f"[+] Found {len(elements)} elements. Starting iteration...")
            for img in elements:
                try:
                    src = img.get_attribute("src")
                    # Отсекаем пустые ссылки и заглушки
                    if src and "no-photo.png" not in src:
                        if src not in product_images:
                            product_images.append(src)
                except Exception as iter_e:
                    print(f"[!] Error during element iteration: {iter_e}")
        else:
            print("[!] No images found in the active flex block.")

        data_results['images'] = product_images
        print(f"[+] Final image list: {product_images}")
        
        # STEP 9: Saving to Django Database
        print("[*] Saving to database braincomua_selenium...")

        # Подготовка характеристик для ArrayField (список строк до 100 символов)
        formatted_specs = [
            f"{k}: {v}"[:100] for k, v in data_results['all_specs'].items()
        ]

        try:
            product, created = Product.objects.get_or_create(
                defaults={
                    'title': data_results['full_name'],
                    'sku': data_results['articul'],
                    'price': data_results['price_regular'],
                    'vendor': data_results['vendor'],
                    'color': data_results['color'],
                    'memory': data_results['memory'],
                    'diagonal': data_results['diagonal'],
                    # 'resolution': data_results['resolution'],
                    # 'internal_code': data_results['internal_code'],
                    'reviews_count': int(data_results['reviews_count']),
                    'img_urls': data_results['images'],
                    'specifications': formatted_specs,
                    'link': driver.current_url
                }
            )

            if created:
                print(f"[OK] New product saved: {data_results['articul']}")
            else:
                print(f"[*] Product {data_results['articul']} already exists. Skipping update.")

        except Exception as db_error:
            print(f"[!] Django ORM Error: {db_error}")
        
        
        
        # print("[*] Navigation to detail page initiated.")
        # Optional: Wait for the product page to load by checking for a unique element (e.g., price or breadcrumbs)
        # wait.until(EC.presence_of_element_located((By.XPATH, "//div[contains(@class, 'br-pr-v-i')]")))
        print(f"[+] Successfully arrived at: {driver.current_url}")
        
        
    except Exception as e:
        print(f"[!] Error: {e}")
    finally:
        # Close browser after the task
        driver.quit()

if __name__ == "__main__":
    run_parser()
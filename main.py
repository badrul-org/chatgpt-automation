from undetected_chromedriver import ChromeOptions, Chrome
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
import seleniumwire.undetected_chromedriver as uc

import time
import sys
import json
from twocaptcha import TwoCaptcha
from locators import ChatGPTLocators
import ssl
import urllib3

# Disable SSL warnings and verification
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

class ChatGPT:
    def __init__(self):
        try:
            # Initialize driver attribute first
            self.driver = None
            # Close any existing driver instances if they exist
            try:
                if hasattr(self, 'driver') and self.driver:
                    self.driver.quit()
            except:
                pass
            # Setup new driver
            self.driver = self.setup_driver()
        except Exception as e:
            print(f"Error setting up driver: {e}")
            raise e
        
    def setup_driver(self):
        try:
            # Disable SSL verification globally
            ssl._create_default_https_context = ssl._create_unverified_context
            
            user_agent = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
            # Use HTTP proxy URLs (most proxy servers use HTTP)
            proxy = 'http://mefalp_RNdEj:AlphaCode7=yz~@us-pr.oxylabs.io:10000'
            #proxy = 'http://wfBmJxYY9YQlAjHC:25w2qIlWDXmFtS9e_country-de@geo.iproyal.com:12321'
            seleniumwire_options = {
                'proxy': {
                    'http': proxy,
                    'https': proxy,
                    'no_proxy': 'localhost,127.0.0.1'
                }
            }
            
            options = ChromeOptions()
            options.add_argument('--headless=new')
            # Basic options
            options.add_argument('--no-sandbox')
            options.add_argument('--disable-dev-shm-usage')
            options.add_argument('--disable-gpu')
            options.add_argument('--disable-extensions')
            options.add_argument('--disable-infobars')
            options.add_argument('--disable-notifications')
            options.add_argument('--disable-popup-blocking')
            options.add_argument(f'--user-agent={user_agent}')
            options.add_argument('--window-size=1920,1080')
                # Anti-detection options
            options.add_argument('--disable-blink-features=AutomationControlled')
            options.add_argument('--disable-web-security')
            options.add_argument('--allow-running-insecure-content')
            options.add_argument('--disable-features=VizDisplayCompositor')
            options.add_argument('--disable-ipc-flooding-protection')
            options.add_argument('--disable-hang-monitor')
            options.add_argument('--disable-prompt-on-repost')
            options.add_argument('--disable-sync')
            options.add_argument('--disable-translate')
            options.add_argument('--disable-background-timer-throttling')
            options.add_argument('--disable-renderer-backgrounding')
            options.add_argument('--disable-backgrounding-occluded-windows')
            options.add_argument('--disable-client-side-phishing-detection')
            options.add_argument('--disable-popup-blocking')
            options.add_argument('--disable-prompt-on-repost')
            options.add_argument('--disable-hang-monitor')
            options.add_argument('--disable-sync')
            options.add_argument('--disable-translate')
            
            options.add_argument('--ignore-ssl-errors')
            options.add_argument('--ignore-certificate-errors')
            options.add_argument('--ignore-certificate-errors-spki-list')
            options.add_argument('--ignore-ssl-errors-list')
            options.add_argument('--disable-ssl-verification')
            options.add_argument('--allow-insecure-localhost')
            # Additional anti-detection
            options.add_argument('--disable-extensions-http-throttling')
            options.add_argument('--disable-background-timer-throttling')
            options.add_argument('--disable-renderer-backgrounding')
            options.add_argument('--disable-backgrounding-occluded-windows')
            options.add_argument('--disable-features=TranslateUI')
            options.add_argument('--disable-features=BlinkGenPropertyTrees')
            options.add_argument('--disable-features=VizDisplayCompositor')
            options.add_argument('--disable-features=AudioServiceOutOfProcess')
            options.add_argument('--disable-features=MediaRouter')
            options.add_argument('--disable-features=WebRTC')
            options.add_argument('--disable-features=WebRtcHideLocalIpsWithMdns')
            options.add_argument('--disable-features=WebRtcUseMinMaxVEADimensions')
            options.add_argument('--disable-features=WebRtcUseMinMaxVEADimensions')
            options.add_argument('--disable-features=WebRtcUseMinMaxVEADimensions')
            # options.add_argument(f'--proxy-server=http://p.webshare.io:9999')
            driver = Chrome(options=options)
            time.sleep(3)
            self.check_proxy(driver)
            driver.get('https://chatgpt.com/auth/login')
            return driver
        except Exception as e:
            print(f"Error setting up driver: {e}")
            raise e

    def check_proxy(self, driver):
        try:
            driver.get("https://httpbin.io/ip")
            ip = driver.find_element(By.TAG_NAME, "body").text
            ip = json.loads(ip)['origin']
            print(f"Proxy is working: {ip}")
        except Exception as e:
            print(f"Error checking proxy: {e}")
            raise e
        # try: 
        #     driver.get("https://icanhazip.com")
        #     print(driver.find_element(By.TAG_NAME, "body").text)
        #     time.sleep(20)
        # except Exception as e:
        #     print(f"Error checking proxy: {e}")
        #     raise e

    def safe_screenshot(self, filename):
        """Safely take a screenshot without causing errors"""
        try:
            if self.driver and hasattr(self.driver, 'save_screenshot'):
                self.driver.save_screenshot(filename)
                print(f"Screenshot saved as {filename}")
        except Exception as e:
            print(f"Could not take screenshot: {e}")

    def safe_quit(self):
        """Safely quit the driver without causing errors"""
        try:
            if self.driver and hasattr(self.driver, 'quit'):
                self.driver.quit()
                print("Browser closed successfully")
        except Exception as e:
            print(f"Error closing browser: {e}")
    def save_session(self, email):
        self.driver.get('https://chatgpt.com/api/auth/session')
        time.sleep(3)
        json_data = self.driver.find_element(By.TAG_NAME, "body").text
        json_data = json.loads(json_data)
        name = email.split('@')[0]
        with open(f'Data/{name}.json', 'w') as f:
            json.dump(json_data, f)
        print(f'Session saved as Data/{name}.json')
    def login_with_email(self):
        try:
            login_button = WebDriverWait(self.driver, 20).until(EC.element_to_be_clickable((By.XPATH, ChatGPTLocators.LOGIN_BUTTON)))
            login_button.click()
            ask_email = input('Enter your email: ')
            if 'api/auth/error' in self.driver.current_url:
                solver = TwoCaptcha('c48bb7abbaf906c86da7dba91c419d1e')
                result = solver.turnstile(site_key='0x4AAAAAAADnPIDROrmt1Wwj', page_url=self.driver.current_url)
                print(result)
            # ask_email = input('Enter your email: ')
            # ask_password = input('Enter your password: ')
            email = WebDriverWait(self.driver, 30).until(EC.presence_of_element_located((By.XPATH, ChatGPTLocators.EMAIL_INPUT)))
            email.send_keys(ask_email)
            time.sleep(1)
            continue_button = WebDriverWait(self.driver, 20).until(EC.element_to_be_clickable((By.XPATH, ChatGPTLocators.CONTINUE_BUTTON)))
            continue_button.click()
            time.sleep(10)
            if 'create-account/password' in self.driver.current_url:
                print('New account detected')
                ask_password = input('Enter your Password for New account: ')
                self.login_with_new_account(ask_email,ask_password)
            if 'signin/identifier?' in self.driver.current_url:
                print('Email is valid')
                print('Google login detected')
                ask_password = input('Enter your Password for Google login: ')
                self.login_with_google(ask_email,ask_password)
            else:
                print('Email is valid')
                print('Password login detected')
                ask_password = input('Enter your Password: ')
                password = WebDriverWait(self.driver, 20).until(EC.presence_of_element_located((By.XPATH, ChatGPTLocators.PASSWORD_INPUT)))
                password.send_keys(ask_password)

                self.driver.find_element(By.XPATH, ChatGPTLocators.SUBMIT_BUTTON).click()

                time.sleep(5)
                code = WebDriverWait(self.driver, 20).until(EC.presence_of_element_located((By.XPATH, ChatGPTLocators.VERIFICATION_CODE_INPUT)))
                if code:
                    print('Code detected')
                    code_input = input('Enter the code: ')
                    code.send_keys(code_input)
                    time.sleep(2)
                    continue_button = WebDriverWait(self.driver, 20).until(EC.element_to_be_clickable((By.XPATH, ChatGPTLocators.CONTINUE_BUTTON)))
                    continue_button.click()
                    time.sleep(10)
                    print('Login successful')
                    self.save_session(ask_email)
                    print(f'Session saved as Data/{ask_email}.json')
                else:
                    print('No code detected')
                    print('Login successful')
                    self.save_session(ask_email)
                    print(f'Session saved as Data/{ask_email}.json')
        except Exception as e:
            print(f"Error during email login: {e}")
            self.safe_screenshot('screenshot.png')
        finally:
            # Don't quit here, let user decide when to close
            print("Press Enter to close the browser...")
            input()
    def login_with_new_account(self, ask_email, ask_password):
        try:
            password = WebDriverWait(self.driver, 20).until(EC.presence_of_element_located((By.XPATH, ChatGPTLocators.NEW_ACCOUNT_PASSWORD_INPUT)))
            password.send_keys(ask_password)
            time.sleep(1)
            submit_button = WebDriverWait(self.driver, 20).until(EC.element_to_be_clickable((By.XPATH, ChatGPTLocators.NEW_ACCOUNT_SUBMIT_BUTTON)))
            submit_button.click()
            time.sleep(5)
            if 'email-verification' in self.driver.current_url:
                print('Email verification detected')
                code = WebDriverWait(self.driver, 20).until(EC.presence_of_element_located((By.XPATH, ChatGPTLocators.NEW_ACCOUNT_EMAIL_VERIFICATION_CODE_INPUT)))
                code.send_keys(code)
                time.sleep(1)
                submit_button = WebDriverWait(self.driver, 20).until(EC.element_to_be_clickable((By.XPATH, ChatGPTLocators.NEW_ACCOUNT_EMAIL_VERIFICATION_CODE_SUBMIT_BUTTON)))
                submit_button.click()
            else:
                if 'https://chatgpt.com/' in self.driver.current_url:
                    print('Login successful')
                    self.save_session(ask_email)
                    print(f'Session saved as Data/{ask_email}.json')
                else:
                    print('Login failed')
                    self.safe_screenshot('screenshot.png')
                    with open('errolink.txt', 'w') as f:
                        f.write(self.driver.current_url)
                    sys.exit()
            if 'about-you' in self.driver.current_url:
                print('About you detected')
                name = WebDriverWait(self.driver, 20).until(EC.presence_of_element_located((By.XPATH, ChatGPTLocators.FULL_NAME_INPUT)))
                name.send_keys(ask_email)
                time.sleep(1)
                date = WebDriverWait(self.driver, 20).until(EC.presence_of_element_located((By.XPATH, ChatGPTLocators.DATE_FIELD_INPUT)))
                date.send_keys(date)
                time.sleep(1)
                month = WebDriverWait(self.driver, 20).until(EC.presence_of_element_located((By.XPATH, ChatGPTLocators.MONTH_FIELD_INPUT)))
                month.send_keys(month)
                time.sleep(1)
                year = WebDriverWait(self.driver, 20).until(EC.presence_of_element_located((By.XPATH, ChatGPTLocators.YEAR_FIELD_INPUT)))
                year.send_keys(year)
                time.sleep(1)
                submit_button = WebDriverWait(self.driver, 20).until(EC.element_to_be_clickable((By.XPATH, ChatGPTLocators.NEW_ACCOUNT_CONTINUE_BUTTON)))
                submit_button.click()
                time.sleep(5)
            if 'https://chatgpt.com/' in self.driver.current_url:
                print('Login successful')
                self.save_session(ask_email)
                print(f'Session saved as Data/{ask_email}.json')
        except Exception as e:
            print(f"Error during new account login: {e}")
            self.safe_screenshot('screenshot.png')
            with open('errolink.txt', 'w') as f:
                f.write(self.driver.current_url)
            sys.exit()

    def login_with_google(self, ask_email, ask_password):
        try:
            next_button = WebDriverWait(self.driver, 20).until(EC.element_to_be_clickable((By.XPATH, ChatGPTLocators.GOOGLE_NEXT_BUTTON)))
            next_button.click()
            time.sleep(5)
            if "/signin/identifier?" not in self.driver.current_url:
                print('Email or phone number is valid')
                if "challenge/pwd?" in self.driver.current_url:
                    password = WebDriverWait(self.driver, 20).until(EC.presence_of_element_located((By.XPATH, ChatGPTLocators.PASSWORD_INPUT)))
                    password.send_keys(ask_password+'\n')
                    time.sleep(5)
                if "challenge/pwd?" not in self.driver.current_url:
                    print('Password is valid')
                if "challenge/dp?" in self.driver.current_url:
                    print('2FA is enabled')
                    code = WebDriverWait(self.driver, 20).until(EC.presence_of_element_located((By.XPATH, ChatGPTLocators.TWOFA_CODE_ELEMENT)))
                    code_text = code.text
                    print(f'Please Select the code {code_text} on your device')
                    code_input = input('Have you selected the code? (y/n): ')
                    if code_input == 'y':
                        print('Code selected successfully')
                        time.sleep(15)
                        try:
                            code = WebDriverWait(self.driver, 20).until(EC.presence_of_element_located((By.XPATH, ChatGPTLocators.TWOFA_CODE_ELEMENT)))
                            code_text = code.text
                            print(f'Please Select another code {code_text} on your device')
                            code_input = input('Have you selected the code? (y/n): ')
                            if code_input == 'y':
                                print('Code selected successfully')
                            else:
                                print('Code not selected')
                                sys.exit()
                        except Exception as e:
                            print(f"Error during 2FA: {e}")
                            self.safe_screenshot('screenshot.png')
                            with open('errolink.txt', 'w') as f:
                                f.write(self.driver.current_url)
                            sys.exit()
                    else:
                        print('Code not selected')
                        sys.exit()
                    time.sleep(5)
                if "oauth/id?" in self.driver.current_url:
                    continue_button = WebDriverWait(self.driver, 20).until(EC.element_to_be_clickable((By.XPATH, ChatGPTLocators.OAUTH_CONTINUE_BUTTON)))
                    continue_button.click()
                    time.sleep(5)
                if "https://chatgpt.com/" in self.driver.current_url:
                    print('Login successful')
                    self.save_session(ask_email)
                    print(f'Session saved as Data/{ask_email}.json')
                else:
                    print('Login failed')   
                    self.safe_screenshot('screenshot.png')
                    with open('errolink.txt', 'w') as f:
                        f.write(self.driver.current_url)
            else:
                print('Login failed')
                self.safe_screenshot('screenshot.png')
                with open('errolink.txt', 'w') as f:
                    f.write(self.driver.current_url)
        except Exception as e:
            print(f"Error during Google login: {e}")
            self.safe_screenshot('screenshot.png')
            with open('errolink.txt', 'w') as f:
                f.write(self.driver.current_url)
        finally:
            # Don't quit here, let user decide when to close
            print("Press Enter to close the browser...")
            self.safe_quit()

if __name__ == '__main__':
    chatgpt = ChatGPT()
    # user_input = input('Enter your login method (email/google): ')
    # print(f'You have selected {user_input} login method')
    # user_input = user_input.lower()
    
    chatgpt.login_with_email()
    
    
    
    # Clean up at the end
    if 'chatgpt' in locals():
        chatgpt.safe_quit()



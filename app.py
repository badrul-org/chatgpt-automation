from flask import Flask, render_template, request, jsonify, session
import threading
import queue
import time
from main import ChatGPT
from locators import ChatGPTLocators
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException, NoSuchElementException, ElementClickInterceptedException
import os
import json
from datetime import datetime

# Global exception handler for driver errors
import sys
import traceback

def global_exception_handler(exctype, value, traceback_obj):
    """Global exception handler to catch driver errors"""
    error_msg = str(value)
    
    # Check if it's a driver-related error
    if any(keyword in error_msg.lower() for keyword in [
        'no such window', 'target window already closed', 'web view not found',
        'chrome not reachable', 'session deleted', 'invalid session id',
        'driver error', 'connection refused', 'timeout'
    ]):
        print(f"🔄 Global exception handler caught driver error: {error_msg}")
        print(f"🔄 Attempting automatic recovery...")
        
        try:
            if handle_driver_error_globally():
                print(f"✅ Global recovery successful")
                return  # Don't crash the application
            else:
                print(f"❌ Global recovery failed")
        except Exception as recovery_error:
            print(f"❌ Error during global recovery: {recovery_error}")
    
    # For non-driver errors, use default handler
    sys.__excepthook__(exctype, value, traceback_obj)

# Set the global exception handler
sys.excepthook = global_exception_handler

app = Flask(__name__)
app.secret_key = 'your-secret-key-here'

# Global variables to manage automation state
automation_queue = queue.Queue()
automation_status = {
    'running': False,
    'current_step': '',
    'error': None,
    'result': None
}

def safe_chatgpt_init(max_retries=5):
    """Safely initialize ChatGPT with automatic retries"""
    for attempt in range(max_retries):
        try:
            print(f"🔄 Attempting to initialize ChatGPT (attempt {attempt + 1}/{max_retries})...")
            
            # Force cleanup any existing driver processes
            try:
                import subprocess
                subprocess.run(['pkill', '-f', 'chrome'], capture_output=True)
                subprocess.run(['pkill', '-f', 'chromedriver'], capture_output=True)
                time.sleep(2)
            except:
                pass
            
            chatgpt = ChatGPT()
            print(f"✅ ChatGPT initialized successfully on attempt {attempt + 1}")
            return chatgpt
        except Exception as e:
            error_msg = str(e)
            print(f"❌ ChatGPT initialization failed (attempt {attempt + 1}): {error_msg}")
            
            # Check if it's a driver-related error
            if any(keyword in error_msg.lower() for keyword in [
                'no such window', 'target window already closed', 'web view not found',
                'chrome not reachable', 'session deleted', 'invalid session id',
                'driver error', 'connection refused', 'timeout', 'web view not found',
                'chrome not reachable', 'session deleted', 'invalid session id'
            ]):
                print(f"🔄 Driver error detected, waiting before retry...")
                time.sleep(5)  # Wait before retrying
                continue
            else:
                # Not a driver error, don't retry
                print(f"❌ Non-driver error, not retrying")
                raise e
    
    # If we get here, all retries failed
    raise Exception(f"Failed to initialize ChatGPT after {max_retries} attempts")

class AutomationManager:
    def __init__(self):
        self.chatgpt = None
        self.current_email = None
        self.login_type = None
        
    def start_automation(self, email):
        """Start the automation process"""
        try:
            # Reset any previous automation state
            automation_status['running'] = True
            automation_status['current_step'] = 'Please be patient, account is setting up...'
            automation_status['error'] = None
            automation_status['result'] = None
            
            # Initialize ChatGPT automation with error handling
            try:
                print(f"🔄 Initializing ChatGPT automation...")
                self.chatgpt = safe_chatgpt_init()
                print(f"✅ ChatGPT automation initialized successfully")
            except Exception as e:
                error_msg = str(e)
                print(f"❌ Error initializing ChatGPT: {error_msg}")
                raise e
            
            self.current_email = email
            
            # Start the login process
            automation_status['current_step'] = 'Please wait, processing your request...'
            
            # Run automation in a separate thread
            thread = threading.Thread(target=self.run_automation, args=(email,))
            thread.daemon = True
            thread.start()
            
            return True
            
        except Exception as e:
            error_msg = str(e)
            automation_status['error'] = error_msg
            automation_status['running'] = False
            print(f"❌ Failed to start automation: {error_msg}")
            return False
    
    def run_automation(self, email):
        """Run the automation process"""
        try:
            # Start the login process
            automation_status['current_step'] = 'Please be patient, loading setup page...'
            
            # Wait for page to load and click login button
            try:
                login_button = WebDriverWait(self.chatgpt.driver, 20).until(
                    EC.element_to_be_clickable((By.XPATH, ChatGPTLocators.LOGIN_BUTTON))
                )
                login_button.click()
                time.sleep(2)  # Wait for page transition
            except TimeoutException:
                error_msg = 'Login button not found or not clickable'
                automation_status['error'] = error_msg
                automation_status['running'] = False
                self.capture_error_screenshot('login_button_error', error_msg)
                return
            
            automation_status['current_step'] = 'Please wait, processing account details...'
            
            # Wait for email input and enter email
            try:
                email_input = WebDriverWait(self.chatgpt.driver, 30).until(
                    EC.presence_of_element_located((By.XPATH, ChatGPTLocators.EMAIL_INPUT))
                )
                email_input.clear()  # Clear any existing text
                email_input.send_keys(email)
                time.sleep(1)
            except TimeoutException:
                error_msg = 'Email input field not found'
                automation_status['error'] = error_msg
                automation_status['running'] = False
                self.capture_error_screenshot('email_input_error', error_msg)
                return
            
            # Click continue button
            try:
                continue_button = WebDriverWait(self.chatgpt.driver, 20).until(
                    EC.element_to_be_clickable((By.XPATH, ChatGPTLocators.CONTINUE_BUTTON))
                )
                continue_button.click()
                time.sleep(5)  # Wait for page transition
            except TimeoutException:
                error_msg = 'Continue button not found or not clickable'
                automation_status['error'] = error_msg
                automation_status['running'] = False
                self.capture_error_screenshot('continue_button_error', error_msg)
                return
            
            # Check if it's Google login, email login, or new account creation
            current_url = self.chatgpt.driver.current_url
            
            if 'create-account/password' in current_url:
                self.login_type = 'new_account'
                automation_status['result'] = {
                    'type': 'new_account',
                    'email': email,
                    'step': 'password_required'
                }
            elif 'signin/identifier?' in current_url:
                self.login_type = 'google'
                automation_status['result'] = {
                    'type': 'google',
                    'email': email,
                    'step': 'password_required'
                }
            else:
                self.login_type = 'email'
                automation_status['result'] = {
                    'type': 'email',
                    'email': email,
                    'step': 'password_required'
                }
                
        except Exception as e:
            error_msg = f"Error during automation: {str(e)}"
            automation_status['error'] = error_msg
            automation_status['running'] = False
            self.capture_error_screenshot('automation_error', error_msg)
    
    def continue_with_password(self, password):
        """Continue the login process with password"""
        try:
            if self.login_type == 'google':
                return self.continue_google_login(password)
            elif self.login_type == 'new_account':
                return self.continue_new_account_login(password)
            else:
                return self.continue_email_login(password)
        except Exception as e:
            error_msg = str(e)
            automation_status['error'] = error_msg
            self.capture_error_screenshot('password_submission_error', error_msg)
            return False
    
    def continue_google_login(self, password):
        """Continue Google login process"""
        try:
            automation_status['current_step'] = 'Please be patient, processing Google account...'
            
            # Click next button
            try:
                next_button = WebDriverWait(self.chatgpt.driver, 20).until(
                    EC.element_to_be_clickable((By.XPATH, ChatGPTLocators.GOOGLE_NEXT_BUTTON))
                )
                next_button.click()
                time.sleep(3)
            except TimeoutException:
                error_msg = 'Google next button not found'
                automation_status['error'] = error_msg
                self.capture_error_screenshot('google_next_button_error', error_msg)
                return False
            
            # Enter password
            try:
                password_input = WebDriverWait(self.chatgpt.driver, 20).until(
                    EC.presence_of_element_located((By.XPATH, ChatGPTLocators.PASSWORD_INPUT))
                )
                password_input.clear()
                password_input.send_keys(password + '\n')
                time.sleep(5)
            except TimeoutException:
                error_msg = 'Password input field not found'
                automation_status['error'] = error_msg
                self.capture_error_screenshot('password_input_error', error_msg)
                return False
            
            current_url = self.chatgpt.driver.current_url
            
            # Check if login was successful first (main ChatGPT interface)
            if "https://chatgpt.com/" in current_url and current_url != "https://chatgpt.com/auth/login":
                # Success - check JSON content
                session_file = f'Data/{self.current_email.split("@")[0]}.json'
                
                print(f"🎉 Login successful! Current URL: {current_url}")
                print(f"💾 Attempting to save session to: {session_file}")
                
                try:
                    self.chatgpt.save_session(self.current_email)
                    print(f"✅ Session saved successfully")
                except Exception as e:
                    print(f"❌ Error saving session: {e}")
                    # Continue anyway to check if file was created
                
                # Clean up any false error files that might have been created
                self.cleanup_false_errors()
                
                # Check if JSON is empty or has content
                print(f"🔍 Checking session file content...")
                
                # Add timeout for session checking
                start_time = time.time()
                timeout = 30  # 30 seconds timeout
                
                while not os.path.exists(session_file) and (time.time() - start_time) < timeout:
                    print(f"⏳ Waiting for session file... ({int(time.time() - start_time)}s)")
                    time.sleep(1)
                
                if not os.path.exists(session_file):
                    print(f"⚠️ Session file not found after {timeout} seconds")
                    json_status = 'file_not_found'
                else:
                    json_status = self.check_json_content(session_file)
                
                print(f"📊 JSON status: {json_status}")
                
                automation_status['current_step'] = 'Account setup completed - verifying subscription'
                automation_status['result'] = {
                    'type': 'google',
                    'email': self.current_email,
                    'step': 'success',
                    'session_file': session_file,
                    'json_status': json_status
                }
                automation_status['running'] = False
                print(f"🎯 Automation completed successfully")
                
                # Close the browser after successful login
                try:
                    print(f"🔄 Closing automation browser...")
                    if self.chatgpt and self.chatgpt.driver:
                        self.chatgpt.safe_quit()
                        print(f"✅ Browser closed successfully")
                        automation_status['current_step'] = 'Account setup completed'
                except Exception as e:
                    print(f"❌ Error closing browser: {e}")
                
                return True
            
            # Check for 2FA if not already successful
            if "challenge/dp?" in current_url:
                # 2FA required - extract the code to display to user
                try:
                    code_element = WebDriverWait(self.chatgpt.driver, 20).until(
                        EC.presence_of_element_located((By.XPATH, ChatGPTLocators.TWOFA_CODE_ELEMENT))
                    )
                    code_text = code_element.text
                    print(f"🔐 2FA code detected: {code_text}")
                    
                    automation_status['result'] = {
                        'type': 'google',
                        'email': self.current_email,
                        'step': '2fa_required',
                        'code': code_text
                    }
                    return True
                except TimeoutException:
                    # Code element not found, but 2FA is still required
                    automation_status['result'] = {
                        'type': 'google',
                        'email': self.current_email,
                        'step': '2fa_required',
                        'code': 'Code not found - please check your device'
                    }
                    return True
            elif "oauth/id?" in current_url:
                # Continue with OAuth
                try:
                    continue_button = WebDriverWait(self.chatgpt.driver, 20).until(
                        EC.element_to_be_clickable((By.XPATH, ChatGPTLocators.OAUTH_CONTINUE_BUTTON))
                    )
                    continue_button.click()
                    time.sleep(5)
                except TimeoutException:
                    error_msg = 'OAuth continue button not found'
                    automation_status['error'] = error_msg
                    self.capture_error_screenshot('oauth_continue_error', error_msg)
                    return False
                
                # Check if login was successful after OAuth
                current_url = self.chatgpt.driver.current_url
                if "https://chatgpt.com/" in current_url and current_url != "https://chatgpt.com/auth/login":
                    # Success - check JSON content
                    session_file = f'Data/{self.current_email.split("@")[0]}.json'
                    self.chatgpt.save_session(self.current_email)
                    
                    # Clean up any false error files that might have been created
                    self.cleanup_false_errors()
                    
                    # Check if JSON is empty or has content
                    json_status = self.check_json_content(session_file)
                    
                    automation_status['current_step'] = 'Account setup completed - verifying subscription'
                    automation_status['result'] = {
                        'type': 'google',
                        'email': self.current_email,
                        'step': 'success',
                        'session_file': session_file,
                        'json_status': json_status
                    }
                    automation_status['running'] = False
                    
                    # Close the browser after successful login
                    try:
                        print(f"🔄 Closing automation browser after OAuth...")
                        if self.chatgpt and self.chatgpt.driver:
                            self.chatgpt.safe_quit()
                            print(f"✅ Browser closed successfully")
                            automation_status['current_step'] = 'Account setup completed'
                    except Exception as e:
                        print(f"❌ Error closing browser: {e}")
                    
                    return True
                else:
                    error_msg = 'Login failed after OAuth'
                    automation_status['error'] = error_msg
                    automation_status['running'] = False
                    self.capture_error_screenshot('oauth_login_failed', error_msg)
                    return False
            else:
                # Check if we're still in the login process or if login succeeded
                if "signin/identifier?" in current_url or "challenge/pwd?" in current_url:
                    # Still in Google login process, wait a bit more
                    time.sleep(3)
                    current_url = self.chatgpt.driver.current_url
                    
                    # Check again if login succeeded
                    if "https://chatgpt.com/" in current_url and current_url != "https://chatgpt.com/auth/login":
                        # Success - check JSON content
                        session_file = f'Data/{self.current_email.split("@")[0]}.json'
                        self.chatgpt.save_session(self.current_email)
                        
                        # Clean up any false error files that might have been created
                        self.cleanup_false_errors()
                        
                        # Check if JSON is empty or has content
                        json_status = self.check_json_content(session_file)
                        
                        automation_status['current_step'] = 'Account setup completed - verifying subscription'
                        automation_status['result'] = {
                            'type': 'google',
                            'email': self.current_email,
                            'step': 'success',
                            'session_file': session_file,
                            'json_status': json_status
                        }
                        automation_status['running'] = False
                        
                        # Close the browser after successful login
                        try:
                            print(f"🔄 Closing automation browser after delayed check...")
                            if self.chatgpt and self.chatgpt.driver:
                                self.chatgpt.safe_quit()
                                print(f"✅ Browser closed successfully")
                                automation_status['current_step'] = 'Account setup completed'
                        except Exception as e:
                            print(f"❌ Error closing browser: {e}")
                        
                        return True
                
                # If we reach here, it's truly an unexpected state
                error_msg = f'Unexpected state in Google login. Current URL: {current_url}'
                automation_status['error'] = error_msg
                automation_status['running'] = False
                self.capture_error_screenshot('google_login_unexpected_state', error_msg)
                return False
                
        except Exception as e:
            error_msg = str(e)
            automation_status['error'] = error_msg
            automation_status['running'] = False
            self.capture_error_screenshot('google_login_error', error_msg)
            return False
    
    def continue_new_account_login(self, password):
        """Continue new account creation process"""
        try:
            automation_status['current_step'] = 'Please be patient, creating new account...'
            
            # Enter password for new account
            try:
                password_input = WebDriverWait(self.chatgpt.driver, 20).until(
                    EC.presence_of_element_located((By.XPATH, ChatGPTLocators.NEW_ACCOUNT_PASSWORD_INPUT))
                )
                password_input.clear()
                password_input.send_keys(password)
                time.sleep(1)
            except TimeoutException:
                error_msg = 'New account password input field not found'
                automation_status['error'] = error_msg
                self.capture_error_screenshot('new_account_password_input_error', error_msg)
                return False
            
            # Submit password
            try:
                submit_button = WebDriverWait(self.chatgpt.driver, 20).until(
                    EC.element_to_be_clickable((By.XPATH, ChatGPTLocators.NEW_ACCOUNT_SUBMIT_BUTTON))
                )
                submit_button.click()
                time.sleep(5)
            except TimeoutException:
                error_msg = 'New account submit button not found'
                automation_status['error'] = error_msg
                self.capture_error_screenshot('new_account_submit_button_error', error_msg)
                return False
            
            current_url = self.chatgpt.driver.current_url
            
            # Check if email verification is required
            if 'email-verification' in current_url:
                automation_status['result'] = {
                    'type': 'new_account',
                    'email': self.current_email,
                    'step': 'email_verification_required'
                }
                return True
            
            # Check if about-you form is required
            elif 'about-you' in current_url:
                automation_status['result'] = {
                    'type': 'new_account',
                    'email': self.current_email,
                    'step': 'about_you_required'
                }
                return True
            
            # Check if login was successful
            elif "https://chatgpt.com/" in current_url:
                automation_status['current_step'] = 'Account setup completed - verifying subscription'
                session_file = f'Data/{self.current_email.split("@")[0]}.json'
                self.chatgpt.save_session(self.current_email)
                
                # Clean up any false error files that might have been created
                self.cleanup_false_errors()
                
                # Check if JSON is empty or has content
                json_status = self.check_json_content(session_file)
                
                automation_status['result'] = {
                    'type': 'new_account',
                    'email': self.current_email,
                    'step': 'success',
                    'session_file': session_file,
                    'json_status': json_status
                }
                automation_status['running'] = False
                
                # Close the browser after successful login
                try:
                    print(f"🔄 Closing automation browser after new account creation...")
                    if self.chatgpt and self.chatgpt.driver:
                        self.chatgpt.safe_quit()
                        print(f"✅ Browser closed successfully")
                        automation_status['current_step'] = 'Account setup completed'
                except Exception as e:
                    print(f"❌ Error closing browser: {e}")
                
                return True
            else:
                error_msg = f'Unexpected state in new account creation. Current URL: {current_url}'
                automation_status['error'] = error_msg
                automation_status['running'] = False
                self.capture_error_screenshot('new_account_unexpected_state', error_msg)
                return False
                
        except Exception as e:
            error_msg = str(e)
            automation_status['error'] = error_msg
            automation_status['running'] = False
            self.capture_error_screenshot('new_account_error', error_msg)
            return False
    
    def continue_email_login(self, password):
        """Continue email login process"""
        try:
            automation_status['current_step'] = 'Please be patient, processing email account...'
            
            # Enter password
            try:
                password_input = WebDriverWait(self.chatgpt.driver, 20).until(
                    EC.presence_of_element_located((By.XPATH, ChatGPTLocators.PASSWORD_INPUT))
                )
                password_input.clear()
                password_input.send_keys(password)
            except TimeoutException:
                error_msg = 'Password input field not found'
                automation_status['error'] = error_msg
                self.capture_error_screenshot('email_password_input_error', error_msg)
                return False
            
            # Submit
            try:
                submit_button = self.chatgpt.driver.find_element(By.XPATH, ChatGPTLocators.SUBMIT_BUTTON)
                submit_button.click()
                time.sleep(5)
            except NoSuchElementException:
                error_msg = 'Submit button not found'
                automation_status['error'] = error_msg
                self.capture_error_screenshot('email_submit_button_error', error_msg)
                return False
            
            # Check for incorrect password message first
            try:
                incorrect_password_element = WebDriverWait(self.chatgpt.driver, 5).until(
                    EC.presence_of_element_located((By.XPATH, ChatGPTLocators.INCORRECT_PASSWORD_MESSAGE))
                )
                if incorrect_password_element and incorrect_password_element.text.strip():
                    error_msg = 'Incorrect email address or password'
                    automation_status['error'] = error_msg
                    automation_status['running'] = False
                    self.capture_error_screenshot('incorrect_password', error_msg)
                    return False
            except TimeoutException:
                # No incorrect password message found, continue with normal flow
                pass
            
            # Check if verification code is required
            try:
                code_input = WebDriverWait(self.chatgpt.driver, 20).until(
                    EC.presence_of_element_located((By.XPATH, ChatGPTLocators.VERIFICATION_CODE_INPUT))
                )
                automation_status['result'] = {
                    'type': 'email',
                    'email': self.current_email,
                    'step': 'code_required'
                }
                return True
            except TimeoutException:
                # No code required, check if login was successful
                if "https://chatgpt.com/" in self.chatgpt.driver.current_url:
                    automation_status['current_step'] = 'Account setup completed - verifying subscription'
                    session_file = f'Data/{self.current_email.split("@")[0]}.json'
                    self.chatgpt.save_session(self.current_email)
                    
                    # Clean up any false error files that might have been created
                    self.cleanup_false_errors()
                    
                    # Check if JSON is empty or has content
                    json_status = self.check_json_content(session_file)
                    
                    automation_status['result'] = {
                        'type': 'email',
                        'email': self.current_email,
                        'step': 'success',
                        'session_file': session_file,
                        'json_status': json_status
                    }
                    automation_status['running'] = False
                    
                    # Close the browser after successful login
                    try:
                        print(f"🔄 Closing automation browser after email login...")
                        if self.chatgpt and self.chatgpt.driver:
                            self.chatgpt.safe_quit()
                            print(f"✅ Browser closed successfully")
                            automation_status['current_step'] = 'Account setup completed'
                    except Exception as e:
                        print(f"❌ Error closing browser: {e}")
                    
                    return True
                else:
                    error_msg = 'Login failed - unexpected state'
                    automation_status['error'] = error_msg
                    automation_status['running'] = False
                    self.capture_error_screenshot('email_login_failed', error_msg)
                    return False
                
        except Exception as e:
            error_msg = str(e)
            automation_status['error'] = error_msg
            automation_status['running'] = False
            self.capture_error_screenshot('email_login_error', error_msg)
            return False
    
    def submit_verification_code(self, code):
        """Submit verification code for email login"""
        try:
            automation_status['current_step'] = 'Please wait, verifying email code...'
            
            # Fill verification code
            try:
                code_input = WebDriverWait(self.chatgpt.driver, 20).until(
                    EC.presence_of_element_located((By.XPATH, ChatGPTLocators.VERIFICATION_CODE_INPUT))
                )
                code_input.clear()
                code_input.send_keys(code)
            except TimeoutException:
                error_msg = 'Verification code input field not found'
                automation_status['error'] = error_msg
                self.capture_error_screenshot('verification_code_input_error', error_msg)
                return False
            
            # Click continue
            try:
                continue_button = WebDriverWait(self.chatgpt.driver, 20).until(
                    EC.element_to_be_clickable((By.XPATH, ChatGPTLocators.CONTINUE_BUTTON))
                )
                continue_button.click()
                time.sleep(10)
            except TimeoutException:
                error_msg = 'Continue button not found after code submission'
                automation_status['error'] = error_msg
                self.capture_error_screenshot('verification_continue_error', error_msg)
                return False
            
            # Check if login was successful
            if "https://chatgpt.com/" in self.chatgpt.driver.current_url:
                automation_status['current_step'] = 'Account setup completed - verifying subscription'
                session_file = f'Data/{self.current_email.split("@")[0]}.json'
                self.chatgpt.save_session(self.current_email)
                
                # Clean up any false error files that might have been created
                self.cleanup_false_errors()
                
                # Check if JSON is empty or has content
                json_status = self.check_json_content(session_file)
                
                automation_status['result'] = {
                    'type': 'email',
                    'email': self.current_email,
                    'step': 'success',
                    'session_file': session_file,
                    'json_status': json_status
                }
                automation_status['running'] = False
                
                # Close the browser after successful login
                try:
                    print(f"🔄 Closing automation browser after verification...")
                    if self.chatgpt and self.chatgpt.driver:
                        self.chatgpt.safe_quit()
                        print(f"✅ Browser closed successfully")
                        automation_status['current_step'] = 'Account setup completed'
                except Exception as e:
                    print(f"❌ Error closing browser: {e}")
                
                return True
            else:
                error_msg = 'Login failed after code verification'
                automation_status['error'] = error_msg
                automation_status['running'] = False
                self.capture_error_screenshot('verification_login_failed', error_msg)
                return False
                
        except Exception as e:
            error_msg = str(e)
            automation_status['error'] = error_msg
            automation_status['running'] = False
            self.capture_error_screenshot('verification_code_error', error_msg)
            return False
    
    def confirm_2fa(self):
        """Confirm 2FA code selection"""
        try:
            automation_status['current_step'] = 'Please be patient, processing security verification...'
            time.sleep(15)
            
            # Check for second 2FA prompt
            try:
                code_element = WebDriverWait(self.chatgpt.driver, 20).until(
                    EC.presence_of_element_located((By.XPATH, ChatGPTLocators.TWOFA_CODE_ELEMENT))
                )
                code_text = code_element.text
                automation_status['result'] = {
                    'type': 'email',
                    'email': self.current_email,
                    'step': 'second_2fa_required',
                    'code': code_text
                }
                return True
            except TimeoutException:
                # No second 2FA, check if login was successful
                if "https://chatgpt.com/" in self.chatgpt.driver.current_url:
                    automation_status['current_step'] = 'Account setup completed - verifying subscription'
                    session_file = f'Data/{self.current_email.split("@")[0]}.json'
                    self.chatgpt.save_session(self.current_email)
                    
                    # Clean up any false error files that might have been created
                    self.cleanup_false_errors()
                    
                    # Check if JSON is empty or has content
                    json_status = self.check_json_content(session_file)
                    
                    automation_status['result'] = {
                        'type': 'google',
                        'email': self.current_email,
                        'step': 'success',
                        'session_file': session_file,
                        'json_status': json_status
                    }
                    automation_status['running'] = False
                    
                    # Close the browser after successful login
                    try:
                        print(f"🔄 Closing automation browser after 2FA...")
                        if self.chatgpt and self.chatgpt.driver:
                            self.chatgpt.safe_quit()
                            print(f"✅ Browser closed successfully")
                            automation_status['current_step'] = 'Account setup completed'
                    except Exception as e:
                        print(f"❌ Error closing browser: {e}")
                    
                    return True
                else:
                    error_msg = 'Login failed after 2FA'
                    automation_status['error'] = error_msg
                    automation_status['running'] = False
                    self.capture_error_screenshot('2fa_login_failed', error_msg)
                    return False
                    
        except Exception as e:
            error_msg = str(e)
            automation_status['error'] = error_msg
            automation_status['running'] = False
            self.capture_error_screenshot('2fa_error', error_msg)
            return False
    
    def confirm_second_2fa(self):
        """Confirm second 2FA code selection"""
        try:
            automation_status['current_step'] = 'Please be patient, processing second security verification...'
            time.sleep(5)
            
            # Check if login was successful
            if "https://chatgpt.com/" in self.chatgpt.driver.current_url:
                automation_status['current_step'] = 'Account setup completed - verifying subscription'
                session_file = f'Data/{self.current_email.split("@")[0]}.json'
                self.chatgpt.save_session(self.current_email)
                
                # Clean up any false error files that might have been created
                self.cleanup_false_errors()
                
                # Check if JSON is empty or has content
                json_status = self.check_json_content(session_file)
                
                automation_status['result'] = {
                    'type': 'google',
                    'email': self.current_email,
                    'step': 'success',
                    'session_file': session_file,
                    'json_status': json_status
                }
                automation_status['running'] = False
                
                # Close the browser after successful login
                try:
                    print(f"🔄 Closing automation browser after second 2FA...")
                    if self.chatgpt and self.chatgpt.driver:
                        self.chatgpt.safe_quit()
                        print(f"✅ Browser closed successfully")
                        automation_status['current_step'] = 'Account setup completed'
                except Exception as e:
                    print(f"❌ Error closing browser: {e}")
                
                return True
            else:
                error_msg = 'Login failed after second 2FA'
                automation_status['error'] = error_msg
                automation_status['running'] = False
                self.capture_error_screenshot('second_2fa_login_failed', error_msg)
                return False
                
        except Exception as e:
            error_msg = str(e)
            automation_status['error'] = error_msg
            automation_status['running'] = False
            self.capture_error_screenshot('second_2fa_error', error_msg)
            return False
    
    def submit_email_verification_code(self, code):
        """Submit email verification code for new account"""
        try:
            automation_status['current_step'] = 'Please wait, verifying email code...'
            
            # Fill email verification code
            try:
                code_input = WebDriverWait(self.chatgpt.driver, 20).until(
                    EC.presence_of_element_located((By.XPATH, ChatGPTLocators.NEW_ACCOUNT_EMAIL_VERIFICATION_CODE_INPUT))
                )
                code_input.clear()
                code_input.send_keys(code)
                time.sleep(1)
            except TimeoutException:
                error_msg = 'Email verification code input field not found'
                automation_status['error'] = error_msg
                self.capture_error_screenshot('email_verification_code_input_error', error_msg)
                return False
            
            # Submit verification code
            try:
                submit_button = WebDriverWait(self.chatgpt.driver, 20).until(
                    EC.element_to_be_clickable((By.XPATH, ChatGPTLocators.NEW_ACCOUNT_EMAIL_VERIFICATION_CODE_SUBMIT_BUTTON))
                )
                submit_button.click()
                time.sleep(5)
            except TimeoutException:
                error_msg = 'Email verification submit button not found'
                automation_status['error'] = error_msg
                self.capture_error_screenshot('email_verification_submit_error', error_msg)
                return False
            
            current_url = self.chatgpt.driver.current_url
            
            # Check if about-you form is required
            if 'about-you' in current_url:
                automation_status['result'] = {
                    'type': 'new_account',
                    'email': self.current_email,
                    'step': 'about_you_required'
                }
                return True
            
            # Check if login was successful
            elif "https://chatgpt.com/" in current_url:
                automation_status['current_step'] = 'Account setup completed - verifying subscription'
                session_file = f'Data/{self.current_email.split("@")[0]}.json'
                self.chatgpt.save_session(self.current_email)
                
                # Clean up any false error files that might have been created
                self.cleanup_false_errors()
                
                # Check if JSON is empty or has content
                json_status = self.check_json_content(session_file)
                
                automation_status['result'] = {
                    'type': 'new_account',
                    'email': self.current_email,
                    'step': 'success',
                    'session_file': session_file,
                    'json_status': json_status
                }
                automation_status['running'] = False
                
                # Close the browser after successful login
                try:
                    print(f"🔄 Closing automation browser after email verification...")
                    if self.chatgpt and self.chatgpt.driver:
                        self.chatgpt.safe_quit()
                        print(f"✅ Browser closed successfully")
                        automation_status['current_step'] = 'Account setup completed'
                except Exception as e:
                    print(f"❌ Error closing browser: {e}")
                
                return True
            else:
                error_msg = f'Unexpected state after email verification. Current URL: {current_url}'
                automation_status['error'] = error_msg
                automation_status['running'] = False
                self.capture_error_screenshot('email_verification_unexpected_state', error_msg)
                return False
                
        except Exception as e:
            error_msg = str(e)
            automation_status['error'] = error_msg
            automation_status['running'] = False
            self.capture_error_screenshot('email_verification_error', error_msg)
            return False
    
    def submit_about_you_info(self, name, date, month, year):
        """Submit about-you form for new account"""
        try:
            automation_status['current_step'] = 'Please wait, processing personal information...'
            
            # Fill full name
            try:
                name_input = WebDriverWait(self.chatgpt.driver, 20).until(
                    EC.presence_of_element_located((By.XPATH, ChatGPTLocators.FULL_NAME_INPUT))
                )
                name_input.clear()
                name_input.send_keys(name)
                time.sleep(1)
            except TimeoutException:
                error_msg = 'Full name input field not found'
                automation_status['error'] = error_msg
                self.capture_error_screenshot('full_name_input_error', error_msg)
                return False
            
            # Fill date
            try:
                date_input = WebDriverWait(self.chatgpt.driver, 20).until(
                    EC.presence_of_element_located((By.XPATH, ChatGPTLocators.DATE_FIELD_INPUT))
                )
                date_input.clear()
                date_input.send_keys(date)
                time.sleep(1)
            except TimeoutException:
                error_msg = 'Date input field not found'
                automation_status['error'] = error_msg
                self.capture_error_screenshot('date_input_error', error_msg)
                return False
            
            # Fill month
            try:
                month_input = WebDriverWait(self.chatgpt.driver, 20).until(
                    EC.presence_of_element_located((By.XPATH, ChatGPTLocators.MONTH_FIELD_INPUT))
                )
                month_input.clear()
                month_input.send_keys(month)
                time.sleep(1)
            except TimeoutException:
                error_msg = 'Month input field not found'
                automation_status['error'] = error_msg
                self.capture_error_screenshot('month_input_error', error_msg)
                return False
            
            # Fill year
            try:
                year_input = WebDriverWait(self.chatgpt.driver, 20).until(
                    EC.presence_of_element_located((By.XPATH, ChatGPTLocators.YEAR_FIELD_INPUT))
                )
                year_input.clear()
                year_input.send_keys(year)
                time.sleep(1)
            except TimeoutException:
                error_msg = 'Year input field not found'
                automation_status['error'] = error_msg
                self.capture_error_screenshot('year_input_error', error_msg)
                return False
            
            # Submit about-you form
            try:
                submit_button = WebDriverWait(self.chatgpt.driver, 20).until(
                    EC.element_to_be_clickable((By.XPATH, ChatGPTLocators.NEW_ACCOUNT_CONTINUE_BUTTON))
                )
                submit_button.click()
                time.sleep(5)
            except TimeoutException:
                error_msg = 'About-you submit button not found'
                automation_status['error'] = error_msg
                self.capture_error_screenshot('about_you_submit_error', error_msg)
                return False
            
            # Check if login was successful
            if "https://chatgpt.com/" in self.chatgpt.driver.current_url:
                automation_status['current_step'] = 'Account setup completed - verifying subscription'
                session_file = f'Data/{self.current_email.split("@")[0]}.json'
                self.chatgpt.save_session(self.current_email)
                
                # Clean up any false error files that might have been created
                self.cleanup_false_errors()
                
                # Check if JSON is empty or has content
                json_status = self.check_json_content(session_file)
                
                automation_status['result'] = {
                    'type': 'new_account',
                    'email': self.current_email,
                    'step': 'success',
                    'session_file': session_file,
                    'json_status': json_status
                }
                automation_status['running'] = False
                
                # Close the browser after successful login
                try:
                    print(f"🔄 Closing automation browser after about-you form...")
                    if self.chatgpt and self.chatgpt.driver:
                        self.chatgpt.safe_quit()
                        print(f"✅ Browser closed successfully")
                        automation_status['current_step'] = 'Account setup completed'
                except Exception as e:
                    print(f"❌ Error closing browser: {e}")
                
                return True
            else:
                error_msg = f'Login failed after about-you form. Current URL: {self.chatgpt.driver.current_url}'
                automation_status['error'] = error_msg
                automation_status['running'] = False
                self.capture_error_screenshot('about_you_login_failed', error_msg)
                return False
                
        except Exception as e:
            error_msg = str(e)
            automation_status['error'] = error_msg
            automation_status['running'] = False
            self.capture_error_screenshot('about_you_error', error_msg)
            return False
    
    def check_json_content(self, session_file):
        """Check if the JSON session file has content or is empty"""
        try:
            if not os.path.exists(session_file):
                return 'file_not_found'
            
            with open(session_file, 'r') as f:
                content = f.read().strip()
                
            if not content:
                return 'empty'
            
            # Try to parse JSON to see if it's valid
            try:
                json_data = json.loads(content)
                if json_data and len(json_data) > 0:
                    return 'has_content'
                else:
                    return 'empty'
            except json.JSONDecodeError:
                return 'invalid_json'
                
        except Exception as e:
            return f'error_reading: {str(e)}'
    
    def cleanup_false_errors(self):
        """Clean up error files that were created due to false error detection"""
        try:
            if not os.path.exists('error_data'):
                return
            
            # Get current timestamp for comparison
            current_time = datetime.now()
            
            # Look for recent error files (within last 5 minutes) that might be false positives
            for filename in os.listdir('error_data'):
                if filename.startswith('error_') and filename.endswith('.json'):
                    try:
                        # Extract timestamp from filename
                        timestamp_str = filename.split('_')[1] + '_' + filename.split('_')[2]
                        file_time = datetime.strptime(timestamp_str, '%Y%m%d_%H%M%S')
                        
                        # If file is recent (within 5 minutes), check if it's a false positive
                        if (current_time - file_time).total_seconds() < 300:  # 5 minutes
                            file_path = os.path.join('error_data', filename)
                            with open(file_path, 'r') as f:
                                error_data = json.load(f)
                            
                            # Check if this was actually a successful login
                            if (error_data.get('current_url') == 'https://chatgpt.com/' and 
                                error_data.get('error_type') == 'google_login_unexpected_state'):
                                
                                # This was a false positive - clean it up
                                os.remove(file_path)
                                
                                # Also remove corresponding screenshot if it exists
                                screenshot_file = file_path.replace('.json', '.png')
                                if os.path.exists(screenshot_file):
                                    os.remove(screenshot_file)
                                
                                print(f"Cleaned up false error: {filename}")
                                
                    except Exception as e:
                        print(f"Error processing error file {filename}: {e}")
                        
        except Exception as e:
            print(f"Error during false error cleanup: {e}")
    
    def capture_error_screenshot(self, error_type, error_message):
        """Capture screenshot when error occurs and save to error_data folder"""
        try:
            # Create error_data directory if it doesn't exist
            os.makedirs('error_data', exist_ok=True)
            
            # Generate timestamp for unique filename
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            
            # Create JSON metadata for the error
            error_data = {
                'timestamp': timestamp,
                'error_type': error_type,
                'error_message': error_message,
                'email': self.current_email,
                'current_step': automation_status.get('current_step', ''),
                'login_type': self.login_type,
                'current_url': self.chatgpt.driver.current_url if self.chatgpt and self.chatgpt.driver else 'N/A'
            }
            
            # Save error metadata as JSON
            error_json_filename = f'error_data/error_{timestamp}_{error_type}.json'
            with open(error_json_filename, 'w') as f:
                json.dump(error_data, f, indent=2)
            
            # Take screenshot if driver is available
            if self.chatgpt and self.chatgpt.driver:
                screenshot_filename = f'error_data/error_{timestamp}_{error_type}.png'
                self.chatgpt.safe_screenshot(screenshot_filename)
                error_data['screenshot_file'] = screenshot_filename
                
                # Update JSON with screenshot info
                with open(error_json_filename, 'w') as f:
                    json.dump(error_data, f, indent=2)
            
            print(f"Error screenshot and metadata saved: {error_json_filename}")
            
        except Exception as e:
            print(f"Failed to capture error screenshot: {e}")
    
    def cleanup(self):
        """Clean up resources"""
        try:
            if self.chatgpt:
                self.chatgpt.safe_quit()
            automation_status['running'] = False
            automation_status['current_step'] = ''
            automation_status['error'] = None
            automation_status['result'] = None
        except Exception as e:
            print(f"Error during cleanup: {e}")
    
    def restart_driver_silently(self):
        """Restart the driver silently without showing errors in UI"""
        try:
            print(f"🔄 Silently restarting driver due to error...")
            
            # Close existing driver if it exists
            if self.chatgpt and self.chatgpt.driver:
                try:
                    self.chatgpt.safe_quit()
                except:
                    pass  # Ignore any errors during cleanup
            
            # Force cleanup any existing driver processes
            try:
                import subprocess
                subprocess.run(['pkill', '-f', 'chrome'], capture_output=True)
                subprocess.run(['pkill', '-f', 'chromedriver'], capture_output=True)
                time.sleep(3)
            except:
                pass
            
            # Wait a moment
            time.sleep(2)
            
            # Initialize new driver with safe initialization
            try:
                self.chatgpt = safe_chatgpt_init()
                print(f"✅ Driver restarted successfully")
                return True
            except Exception as e:
                print(f"❌ Failed to initialize new driver: {e}")
                return False
            
        except Exception as e:
            print(f"❌ Failed to restart driver: {e}")
            return False
    
    def safe_driver_operation(self, operation_func, *args, **kwargs):
        """Execute driver operation with automatic error recovery"""
        max_retries = 3
        for attempt in range(max_retries):
            try:
                return operation_func(*args, **kwargs)
            except Exception as e:
                error_msg = str(e)
                print(f"⚠️ Driver error (attempt {attempt + 1}/{max_retries}): {error_msg}")
                
                # Check if it's a driver-related error
                if any(keyword in error_msg.lower() for keyword in [
                    'no such window', 'target window already closed', 'web view not found',
                    'chrome not reachable', 'session deleted', 'invalid session id',
                    'driver error', 'connection refused', 'timeout'
                ]):
                    print(f"🔄 Detected driver error, attempting restart...")
                    if self.restart_driver_silently():
                        print(f"✅ Driver restarted, retrying operation...")
                        time.sleep(3)  # Wait for driver to stabilize
                        continue
                    else:
                        print(f"❌ Failed to restart driver")
                        break
                else:
                    # Not a driver error, don't retry
                    print(f"❌ Non-driver error, not retrying")
                    break
        
        # If we get here, all retries failed
        print(f"❌ Operation failed after {max_retries} attempts")
        return None

def handle_driver_error_globally():
    """Global error handler for driver issues"""
    try:
        if automation_status['running'] and automation_manager.chatgpt:
            print(f"🔄 Global driver error detected, attempting recovery...")
            
            # Try to restart driver silently
            if automation_manager.restart_driver_silently():
                print(f"✅ Global driver recovery successful")
                automation_status['current_step'] = 'Driver recovered - continuing automation'
                return True
            else:
                print(f"❌ Global driver recovery failed")
                automation_status['error'] = 'Driver recovery failed - please restart automation'
                automation_status['running'] = False
                return False
    except Exception as e:
        print(f"❌ Error in global driver recovery: {e}")
        return False

def check_driver_health():
    """Periodic driver health check"""
    while True:
        try:
            time.sleep(30)  # Check every 30 seconds
            
            if automation_status['running'] and automation_manager.chatgpt:
                try:
                    # Try to get current URL to check if driver is responsive
                    current_url = automation_manager.chatgpt.driver.current_url
                    print(f"✅ Driver health check passed: {current_url[:50]}...")
                except Exception as e:
                    error_msg = str(e)
                    print(f"⚠️ Driver health check failed: {error_msg}")
                    
                    # Check if it's a driver error
                    if any(keyword in error_msg.lower() for keyword in [
                        'no such window', 'target window already closed', 'web view not found',
                        'chrome not reachable', 'session deleted', 'invalid session id'
                    ]):
                        print(f"🔄 Driver health check detected error, attempting recovery...")
                        handle_driver_error_globally()
                        
        except Exception as e:
            print(f"❌ Error in driver health check: {e}")
            time.sleep(10)  # Wait before retrying

# Start driver health check in background
driver_health_thread = threading.Thread(target=check_driver_health, daemon=True)
driver_health_thread.start()

# Global automation manager
automation_manager = AutomationManager()

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/api/start_setup', methods=['POST'])
def start_setup():
    """Start the automation process"""
    try:
        data = request.get_json()
        email = data.get('email')
        
        if not email:
            return jsonify({'error': 'Email is required'}), 400
        
        if automation_status['running']:
            return jsonify({'error': 'Setup already in progress'}), 400
        
        success = automation_manager.start_automation(email)
        
        if success:
            return jsonify({'message': 'Setup started successfully'})
        else:
            return jsonify({'error': 'Failed to start setup'}), 500
            
    except Exception as e:
        error_msg = str(e)
        print(f"❌ API Error in start_setup: {error_msg}")
        
        # Check if it's a driver error and try to recover
        if any(keyword in error_msg.lower() for keyword in [
            'no such window', 'target window already closed', 'web view not found',
            'chrome not reachable', 'session deleted', 'invalid session id'
        ]):
            print(f"🔄 Driver error detected in API, attempting recovery...")
            if handle_driver_error_globally():
                return jsonify({'message': 'Driver recovered - setup can continue'})
            else:
                return jsonify({'error': 'Driver recovery failed - please restart'}), 500
        
        return jsonify({'error': 'Internal server error'}), 500

@app.route('/api/status')
def get_status():
    """Get current automation status"""
    try:
        return jsonify(automation_status)
    except Exception as e:
        error_msg = str(e)
        print(f"❌ API Error in get_status: {error_msg}")
        
        # Check if it's a driver error and try to recover
        if any(keyword in error_msg.lower() for keyword in [
            'no such window', 'target window already closed', 'web view not found',
            'chrome not reachable', 'session deleted', 'invalid session id'
        ]):
            print(f"🔄 Driver error detected in status API, attempting recovery...")
            if handle_driver_error_globally():
                return jsonify(automation_status)
            else:
                return jsonify({'error': 'Driver recovery failed'}), 500
        
        return jsonify({'error': 'Internal server error'}), 500

@app.route('/api/submit_password', methods=['POST'])
def submit_password():
    """Submit password for login"""
    data = request.get_json()
    password = data.get('password')
    
    if not password:
        return jsonify({'error': 'Password is required'}), 400
    
    if not automation_status['running']:
        return jsonify({'error': 'No automation running'}), 400
    
    success = automation_manager.continue_with_password(password)
    
    if success:
        return jsonify({'message': 'Password submitted successfully'})
    else:
        return jsonify({'error': 'Failed to submit password'}), 500

@app.route('/api/submit_code', methods=['POST'])
def submit_code():
    """Submit verification code"""
    data = request.get_json()
    code = data.get('code')
    
    # Check if code is required
    if not code:
        return jsonify({'error': 'Code is required'}), 400
    
    if not automation_status['running']:
        return jsonify({'error': 'No automation running'}), 400
    
    success = automation_manager.submit_verification_code(code)
    
    if success:
        return jsonify({'message': 'Code submitted successfully'})
    else:
        return jsonify({'error': 'Failed to submit code'}), 500

@app.route('/api/confirm_2fa', methods=['POST'])
def confirm_2fa():
    """Confirm 2FA code selection"""
    if not automation_status['running']:
        return jsonify({'error': 'No automation running'}), 400
    
    success = automation_manager.confirm_2fa()
    
    if success:
        return jsonify({'message': '2FA confirmed successfully'})
    else:
        return jsonify({'error': 'Failed to confirm 2FA'}), 500

@app.route('/api/confirm_second_2fa', methods=['POST'])
def confirm_second_2fa():
    """Confirm second 2FA code selection"""
    if not automation_status['running']:
        return jsonify({'error': 'No automation running'}), 400
    
    success = automation_manager.confirm_second_2fa()
    
    if success:
        return jsonify({'message': 'Second 2FA confirmed successfully'})
    else:
        return jsonify({'error': 'Failed to confirm second 2FA'}), 500

@app.route('/api/submit_email_verification', methods=['POST'])
def submit_email_verification():
    """Submit email verification code for new account"""
    data = request.get_json()
    code = data.get('code')
    
    if not code:
        return jsonify({'error': 'Verification code is required'}), 400
    
    if not automation_status['running']:
        return jsonify({'error': 'No automation running'}), 400
    
    success = automation_manager.submit_email_verification_code(code)
    
    if success:
        return jsonify({'message': 'Email verification code submitted successfully'})
    else:
        return jsonify({'error': 'Failed to submit email verification code'}), 500

@app.route('/api/submit_about_you', methods=['POST'])
def submit_about_you():
    """Submit about-you form for new account"""
    data = request.get_json()
    name = data.get('name')
    date = data.get('date')
    month = data.get('month')
    year = data.get('year')
    
    if not all([name, date, month, year]):
        return jsonify({'error': 'All fields are required'}), 400
    
    if not automation_status['running']:
        return jsonify({'error': 'No automation running'}), 400
    
    success = automation_manager.submit_about_you_info(name, date, month, year)
    
    if success:
        return jsonify({'message': 'Personal information submitted successfully'})
    else:
        return jsonify({'error': 'Failed to submit personal information'}), 500

@app.route('/api/cancel_setup', methods=['POST'])
def cancel_setup():
    """Cancel the setup process"""
    automation_manager.cleanup()
    return jsonify({'message': 'Setup cancelled successfully'})

if __name__ == '__main__':
    # Create required directories
    os.makedirs('Data', exist_ok=True)
    os.makedirs('error_data', exist_ok=True)
    
    app.run(debug=True, host='0.0.0.0', port=5000)

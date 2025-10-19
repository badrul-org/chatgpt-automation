# Centralized locators for ChatGPT automation
# All XPath selectors and locator methods are defined here

class ChatGPTLocators:
    """Centralized locators for ChatGPT automation"""
    
    # Login button
    LOGIN_BUTTON = '//button[@data-testid="login-button"]'
    
    # Email input
    EMAIL_INPUT = '//input[@type="email"]'
    
    # Continue button
    CONTINUE_BUTTON = '//button[normalize-space()="Continue"]'
    
    # Password input
    PASSWORD_INPUT = '//input[@type="password"]'
    
    # Incorrect password message
    INCORRECT_PASSWORD_MESSAGE = '//span[@slot="errorMessage"]'

    # Submit button for password
    SUBMIT_BUTTON = '//button[@type="submit"]'
    
    # Verification code input
    VERIFICATION_CODE_INPUT = '//input[@name="code"]'
    
    # Google login next button
    GOOGLE_NEXT_BUTTON = '//span[normalize-space()="Next"]'
    
    # 2FA code element
    TWOFA_CODE_ELEMENT = '//figure'
    
    # OAuth continue button
    OAUTH_CONTINUE_BUTTON = '//button[normalize-space()="Continue"]'
    
    # Body tag for IP checking
    BODY_TAG = '//body'

    # New account password input
    NEW_ACCOUNT_PASSWORD_INPUT = '//input[@placeholder="Password"]'
    
    # New account submit button
    NEW_ACCOUNT_SUBMIT_BUTTON = '//button[@type="submit"]'

    # New account Email verification code input
    NEW_ACCOUNT_EMAIL_VERIFICATION_CODE_INPUT = '//input[@name="code"]'

    # New account Email verification code submit button
    NEW_ACCOUNT_EMAIL_VERIFICATION_CODE_SUBMIT_BUTTON = '//button[normalize-space()="Continue"]'

    # New account Email verification code resend button
    NEW_ACCOUNT_EMAIL_VERIFICATION_CODE_RESEND_BUTTON = '//button[@value="resend"]'

    # Full Name input
    FULL_NAME_INPUT = '//input[@name="name"]'

    # Date of birth input
    DATE_FIELD_INPUT = '(//div[@role="spinbutton"])[1]'
    
    # Month of birth input
    MONTH_FIELD_INPUT = '(//div[@role="spinbutton"])[2]'
    
    # Year of birth input
    YEAR_FIELD_INPUT = '(//div[@role="spinbutton"])[3]'


    # continue button
    NEW_ACCOUNT_CONTINUE_BUTTON = '//button[normalize-space()="Continue"]'






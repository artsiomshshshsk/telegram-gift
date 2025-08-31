# Telegram Gift Buyer


python gift_buyer.py --balance 1000 --api-id <id> --api-hash "<hash>" autobuy


An intelligent Telegram gift buying script that automatically monitors for limited gifts and purchases the most expensive affordable gift in stock.

## Features

- 🤖 **Autobuy Mode**: Continuously monitors for new gifts and automatically buys the best available limited gift
- 💰 **Smart Selection**: Always chooses the most expensive gift that fits your budget
- 🎯 **Limited Gift Focus**: Only targets limited edition gifts that are in stock
- 📊 **Real-time Monitoring**: Efficient polling with flood protection and adaptive intervals
- 🛒 **Manual Purchase**: Test individual gift purchases by ID
- 📋 **Gift Listing**: View all available gifts with detailed information

## Installation

1. **Install Python dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

2. **Get your Telegram API credentials:**
   - Visit [my.telegram.org](https://my.telegram.org)
   - Log in with your phone number
   - Create a new application
   - Copy your `api_id` and `api_hash`

3. **Use the script with your credentials:**
   - Pass your API credentials as command line arguments
   - No need to edit the script file

4. **First run authentication:**
   - The first time you run the script, it will ask for your phone number and verification code
   - This creates a session file (e.g., `gifts.session`) for future use

## Usage

### Command Line Interface

The script provides three main commands and requires API credentials:

**Required Arguments:**
- `--balance`: Your star balance
- `--api-id`: Your Telegram API ID
- `--api-hash`: Your Telegram API Hash

**Commands:**

#### 1. List All Gifts
```bash
python gift_buyer.py list --balance 1000 --api-id YOUR_API_ID --api-hash YOUR_API_HASH
```
Shows all available gifts with their status (buyable/not buyable) and affordability.

#### 2. Buy Specific Gift
```bash
python gift_buyer.py buy --id 123456789 --balance 1000 --api-id YOUR_API_ID --api-hash YOUR_API_HASH
```
Attempts to buy a specific gift by ID. **Manual purchases can buy any gift regardless of stock status or limited status**. Useful for testing individual purchases.

#### 3. Autobuy Mode
```bash
python gift_buyer.py autobuy --balance 1000 --api-id YOUR_API_ID --api-hash YOUR_API_HASH
```
Starts automatic monitoring and buying. The script will:
- Continuously poll for new gifts
- **Display the complete gift list on every update** with status indicators
- Automatically purchase the most expensive affordable limited gift
- Update your balance after each purchase
- Stop when balance is depleted
- Use Ctrl+C to stop manually

**Status Indicators:**
- 🟢 **AUTO+MANUAL**: Can be bought by both autobuy and manual commands
- 🟡 **MANUAL ONLY**: Can only be bought manually (non-limited or out of stock)
- 🔴 **NOT BUYABLE**: Cannot be bought (sold out, too expensive, or other restrictions)

### Examples

**Start autobuy with 500 stars:**
```bash
python gift_buyer.py autobuy --balance 500 --api-id 12345678 --api-hash "abcdef1234567890abcdef1234567890"
```

**List all gifts with 1000 star balance:**
```bash
python gift_buyer.py list --balance 1000 --api-id 12345678 --api-hash "abcdef1234567890abcdef1234567890"
```

**Buy gift ID 123456789 with 750 star balance:**
```bash
python gift_buyer.py buy --id 123456789 --balance 750 --api-id 12345678 --api-hash "abcdef1234567890abcdef1234567890"
```
*Note: Manual buy can purchase any gift regardless of stock status or limited status*

### Command Line Arguments

```bash
python gift_buyer.py [COMMAND] [OPTIONS]

Commands:
  list                    List all available gifts
  buy                     Buy a specific gift by ID
  autobuy                 Start automatic monitoring and buying

Required Arguments:
  --balance BALANCE       Your star balance
  --api-id API_ID         Your Telegram API ID
  --api-hash API_HASH     Your Telegram API Hash

Optional Arguments:
  --id GIFT_ID            Gift ID for buy command
  -h, --help             Show help message
```

### Examples

**Basic usage:**
```bash
# List gifts
python gift_buyer.py list --balance 1000 --api-id 12345678 --api-hash "your_api_hash"

# Buy specific gift
python gift_buyer.py buy --id 123456789 --balance 1000 --api-id 12345678 --api-hash "your_api_hash"

# Start autobuy
python gift_buyer.py autobuy --balance 1000 --api-id 12345678 --api-hash "your_api_hash"
```

## How It Works

### Gift Selection Logic
1. **Autobuy Filtering**: Only considers gifts that are:
   - Limited edition (`limited = true`)
   - In stock (`availability_remains > 0`)
   - Not sold out (`sold_out = false`)
   - Affordable within your balance

2. **Manual Buy Filtering**: Can buy any gift that is:
   - Not sold out (`sold_out = false`)
   - Affordable within your balance
   - *No stock availability or limited status restrictions*

3. **Priority**: Among buyable gifts, selects the **most expensive** one to maximize value

3. **Balance Management**: Automatically deducts purchase cost and stops when balance is depleted

### Polling Strategy
- **Base interval**: 0.25 seconds between requests
- **Adaptive backoff**: Increases interval on errors or flood limits
- **Efficient updates**: Only processes changes using Telegram's hash system
- **Flood protection**: Respects server rate limits and waits when requested

## Configuration

### Polling Settings
```python
BASE_POLL_INTERVAL = 0.25   # Seconds between requests
MAX_POLL_INTERVAL = 3.0     # Maximum interval after errors
```

### Session Management
- Session files are stored locally (e.g., `gifts.session`)
- Keep these files secure as they contain your authentication
- Delete session file to force re-authentication

## Error Handling

The script handles various error conditions gracefully:

- **FloodWaitError**: Automatically waits the required time
- **RPC Errors**: Logs errors and continues monitoring
- **Network Issues**: Retries with exponential backoff
- **Authentication**: Handles session expiry and re-authentication

## Safety Features

- ✅ **Balance Protection**: Never exceeds your specified balance
- ✅ **Rate Limiting**: Respects Telegram's API limits
- ✅ **Error Recovery**: Continues operation after temporary failures
- ✅ **Graceful Shutdown**: Clean exit with Ctrl+C

## Troubleshooting

### Common Issues

1. **"API_ID/API_HASH invalid"**
   - Verify your credentials from [my.telegram.org](https://my.telegram.org)
   - Ensure you're using the correct application

2. **"Session expired"**
   - Delete the `.session` file and re-authenticate
   - Check if your phone number has changed

3. **"Flood wait"**
   - This is normal - the script automatically handles it
   - Consider increasing `BASE_POLL_INTERVAL` if frequent

4. **"No gifts found"**
   - Limited gifts may not be available at the moment
   - Check if you're in a region where gifts are available

### Performance Tips

- Use a stable internet connection
- Avoid running multiple instances simultaneously
- Monitor system resources during long autobuy sessions

## Legal and Ethical Considerations

- This script is for personal use only
- Respect Telegram's Terms of Service
- Don't abuse the API or attempt to circumvent rate limits
- Use responsibly and don't interfere with other users

## Support

For issues or questions:
1. Check the troubleshooting section above
2. Verify your API credentials and session
3. Ensure you have the latest version of the script

## License

This project is provided as-is for educational and personal use. Use at your own risk and in accordance with Telegram's Terms of Service.

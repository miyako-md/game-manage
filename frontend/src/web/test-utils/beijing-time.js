// Import this first in a test that expects the words 今天 or 明天. The invented dates are Beijing's, while the page
// names days in the reader's own time zone: on a UTC machine the two differ from 00:00 to 08:00 Beijing time.
process.env.TZ = 'Asia/Shanghai'

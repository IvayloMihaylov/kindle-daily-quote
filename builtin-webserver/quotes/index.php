<?php
/*
 * DAILY QUOTE for the QNAP built-in web server (port 80, no Docker).
 * Does the same job as app/app.py and reads the same quotes.json format.
 *
 *   /quotes/            today's quote
 *   /quotes/?random=1   a different quote
 */

$REFRESH_SECONDS = 3600;          // 0 switches auto-refresh off
$TIMEZONE = 'Europe/London';
$QUOTES_FILE = __DIR__ . '/quotes.json';

error_reporting(0);
date_default_timezone_set($TIMEZONE);
header('Content-Type: text/html; charset=utf-8');
header('Cache-Control: no-store, no-cache, must-revalidate');
header('Pragma: no-cache');

function h($s) { return htmlspecialchars((string) $s, ENT_QUOTES, 'UTF-8'); }

function load_quotes($file, &$error)
{
    $raw = @file_get_contents($file);
    if ($raw === false) { $error = 'the file is missing or cannot be read'; return array(); }
    $list = json_decode(preg_replace('/^\xEF\xBB\xBF/', '', $raw), true);
    if (!is_array($list)) { $error = 'typing mistake: ' . json_last_error_msg(); return array(); }
    $out = array();
    foreach ($list as $q) {
        if (!is_array($q) || (isset($q['enabled']) && $q['enabled'] !== true)) { continue; }
        $q['quote'] = trim(isset($q['quote']) ? $q['quote'] : '');
        if ($q['quote'] === '') { continue; }
        $id = !empty($q['id']) ? (string) $q['id'] : substr(hash('sha256', $q['quote']), 0, 12);
        if (isset($out['q:' . $id])) { $id .= '-' . substr(hash('sha256', $q['quote']), 0, 8); }
        $q['id'] = $id;
        $out['q:' . $id] = $q;
    }
    if (!$out) { $error = 'no quote has "enabled": true'; }
    return $out;
}

/*
 * Goes through every quote once before repeating. The web server often cannot
 * write files, so the order is worked out from the date alone. Adding, removing
 * or switching off a quote therefore reshuffles the order.
 */
function quote_of_the_day($quotes)
{
    $day = (int) floor(gmmktime(0, 0, 0, (int) date('n'), (int) date('j'), (int) date('Y')) / 86400);
    $count = count($quotes);
    $cycle = (int) floor($day / $count);
    $order = shuffled($quotes, $cycle);
    // Never show the same quote on the last day of one round and first of the next.
    if ($count > 2) {
        $before = shuffled($quotes, $cycle - 1);
        if (end($before) === $order[0]) { $order[] = array_shift($order); }
    }
    return $quotes[$order[$day % $count]];
}

function shuffled($quotes, $cycle)
{
    $keys = array();
    foreach ($quotes as $k => $q) { $keys[$k] = hash('sha256', $cycle . ':' . $k); }
    asort($keys, SORT_STRING);
    return array_keys($keys);
}

$error = '';
$quotes = load_quotes($QUOTES_FILE, $error);
$refresh = '';
$nav = '';

if (!$quotes) {
    http_response_code(503);
    $heading = 'Daily Quote';
    $content = '<p class="quote s">There is no quote to show.</p><p class="author">quotes.json: ' . h($error) . '</p>';
    $nav = '<a href="./">Try again</a>';
} else {
    $q = quote_of_the_day($quotes);
    $heading = date('l j F Y');
    if (isset($_GET['random'])) {
        $last = isset($_GET['not']) && is_string($_GET['not']) ? $_GET['not'] : $q['id'];
        $pool = $quotes;
        if (count($pool) > 1) { unset($pool['q:' . $last]); }
        $q = $pool[array_rand($pool)];
        $heading = 'Random quote';
        $nav = '<a href="./">Today</a> &nbsp; ';
    }
    $nav .= '<a href="./?random=1&amp;not=' . h(rawurlencode($q['id'])) . '&amp;r=' . mt_rand(0, 999999) . '">Another quote</a>';
    $n = function_exists('mb_strlen') ? mb_strlen($q['quote'], 'UTF-8') : strlen(utf8_decode($q['quote']));
    $size = $n <= 90 ? 'xl' : ($n <= 170 ? 'l' : ($n <= 290 ? 'm' : ($n <= 460 ? 's' : 'xs')));
    $content = '<p class="quote ' . $size . '">' . h($q['quote']) . '</p><div class="rule">&nbsp;</div>'
        . '<p class="book">' . h(isset($q['book_title']) ? $q['book_title'] : '') . '</p>'
        . '<p class="author">' . h(isset($q['author']) ? $q['author'] : '') . '</p>';
    if ($REFRESH_SECONDS > 0) {
        $refresh = '<meta http-equiv="refresh" content="' . (int) $REFRESH_SECONDS . ';url=./">' . "\n";
    }
}
?>
<!DOCTYPE html PUBLIC "-//W3C//DTD HTML 4.01//EN" "http://www.w3.org/TR/html4/strict.dtd">
<html lang="en">
<head>
<meta http-equiv="Content-Type" content="text/html; charset=utf-8">
<meta name="viewport" content="width=758">
<?php echo $refresh; ?><title>Daily Quote</title>
<style type="text/css">
html, body { height: 100%; margin: 0; padding: 0; }
body { background: #FFFFFF; color: #000000; font-family: Georgia, "Times New Roman", serif; }
table { width: 100%; height: 92%; border-collapse: collapse; }
td { padding: 0 50px; text-align: center; }
.date { height: 70px; font-size: 22px; vertical-align: bottom; }
.main { vertical-align: middle; }
.quote { margin: 0; line-height: 1.4; }
.xl { font-size: 46px; }
.l { font-size: 40px; }
.m { font-size: 34px; }
.s { font-size: 28px; }
.xs { font-size: 23px; }
.rule { width: 90px; margin: 30px auto 22px auto; border-top: 2px solid #000000; font-size: 1px; line-height: 1px; }
.book { margin: 0; font-size: 25px; font-style: italic; }
.author { margin: 8px 0 0 0; font-size: 23px; }
.nav { height: 90px; font-size: 25px; vertical-align: middle; }
a { color: #000000; padding: 14px 24px; border: 2px solid #000000; text-decoration: none; }
</style>
</head>
<body>
<table cellspacing="0" cellpadding="0">
<tr><td class="date"><?php echo $heading; ?></td></tr>
<tr><td class="main"><?php echo $content; ?></td></tr>
<tr><td class="nav"><?php echo $nav; ?></td></tr>
</table>
</body>
</html>

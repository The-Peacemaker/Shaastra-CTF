#!/bin/bash

# Array of motivational quotes
quotes=(
    "The only way to do great work is to love what you do. – Steve Jobs"
    "The journey of a thousand miles begins with one step. – Lao Tzu"
    "Believe you can and you're halfway there. – Theodore Roosevelt"
    "Don’t watch the clock; do what it does. Keep going. – Sam Levenson"
    "You are never too old to set another goal or to dream a new dream. – C.S. Lewis"
    "Keep your face always toward the sunshine—and shadows will fall behind you. – Walt Whitman"
    "The best time to plant a tree was 20 years ago. The second-best time is now. – Chinese Proverb"
    "Your time is limited, don’t waste it living someone else’s life. – Steve Jobs"
)

# Get a random index
random_index=$(($RANDOM % ${#quotes[@]}))

# Output a random quote
echo "${quotes[$random_index]}"

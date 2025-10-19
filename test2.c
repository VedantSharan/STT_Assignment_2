#include <stdio.h>

int main() {
    int secret_number = 42;
    int guess;
    int attempts = 0;
    int game_over = 0;  // 0 = false
    
    printf("Guess the number (1-100): ");
    
    while (!game_over) {
        scanf("%d", &guess);
        attempts = attempts + 1;  // Reassignment
        
        if (guess == secret_number) {
            printf("Correct! Attempts: %d\n", attempts);
            game_over = 1;  // Reassignment to exit loop
        } else if (guess > secret_number) {
            printf("Too high! ");
        } else {
            printf("Too low! ");
        }
        
        if (!game_over) {
            printf("Try again: ");
        }
    }
    return 0;
}
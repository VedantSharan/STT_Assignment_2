#include <stdio.h>

int main() {
    int arr[5] = {3, 1, 4, 1, 5};
    int n = 5;
    int sum = 0;
    float avg;
    int max = arr[0];
    int min = arr[0];
    int i;

    for(i = 0; i < n; i++) {
        sum = sum + arr[i];
        
        if (arr[i] > max) {
            max = arr[i];   
        }
        
        if (arr[i] < min) {
            min = arr[i];    
        }
    }
    
    avg = (float)sum / n;   
    
    printf("Sum: %d, Avg: %.2f, Max: %d, Min: %d\n", sum, avg, max, min);
    return 0;
}
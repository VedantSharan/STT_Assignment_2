#include <stdio.h>

int main() {
    int choice;
    float num1, num2, result;
    int continue_calc = 1;
    
    while (continue_calc) {
        printf("\n1. Add\n2. Subtract\n3. Multiply\n4. Divide\n5. Exit\n");
        printf("Enter choice: ");
        scanf("%d", &choice);
        
        if (choice >= 1 && choice <= 4) {
            printf("Enter two numbers: ");
            scanf("%f %f", &num1, &num2);
        }
        
        switch(choice) {
            case 1:
                result = num1 + num2;  // Definition
                break;
            case 2:
                result = num1 - num2;  // Another definition
                break;
            case 3:
                result = num1 * num2;  // Another definition
                break;
            case 4:
                if (num2 != 0) {
                    result = num1 / num2;  // Another definition
                } else {
                    printf("Error: Division by zero!\n");
                    result = 0;  // Another definition
                }
                break;
            case 5:
                continue_calc = 0;  // Reassignment to exit loop
                break;
            default:
                printf("Invalid choice!\n");
                result = -1;  // Another definition
        }
        
        if (choice >= 1 && choice <= 4) {
            printf("Result: %.2f\n", result);
        }
    }
    
    printf("Goodbye!\n");
    return 0;
}
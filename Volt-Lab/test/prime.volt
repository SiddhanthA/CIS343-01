// Function to check if a number is prime, then make sure the input is a positive whole number, and handle one
fun checkPrime(n) {
  if (!isNumber(n) or n <= 0 or n % 1 != 0) return "error"; 
  if (n == 1) return "not prime";

  //Loop to check for divisors from 2 to the square root of n
  let d = 2;
  while (d * d <= n) {
    // If n is divisible by d, then it is not prime
    if (n % d == 0) return "not prime";
    d = d + 1;
  }
  return "prime";
}

// Test cases
say "2: " + checkPrime(2);
say "1021: " + checkPrime(1021);
say "1023: " + checkPrime(1023);
say "9: " + checkPrime(9);
say "3.14: " + checkPrime(3.14);
say "0: " + checkPrime(0);
say "-3: " + checkPrime(-3);
say "string 42: " + checkPrime("42");
say "598: " + checkPrime(598);
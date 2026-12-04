
// CareerGenie JavaScript

// Get Started Button
const startButton = document.querySelector(".start-btn");

startButton.addEventListener("click", function(event) {
    event.preventDefault();
    alert("Welcome to CareerGenie! Your career journey starts here.");
});

// Login Button
const loginButton = document.querySelector(".login-btn");

loginButton.addEventListener("click", function(event) {
    event.preventDefault();
    alert("Login page is coming soon!");
});

// Navigation Active Effect
const navLinks = document.querySelectorAll("nav a");

navLinks.forEach(link => {
    link.addEventListener("click", function() {
        navLinks.forEach(item => item.classList.remove("active"));
        this.classList.add("active");
    });
});

console.log("CareerGenie Website Loaded Successfully!");

    document.addEventListener("DOMContentLoaded", function () {

        const reduceMotion = window.matchMedia(
            "(prefers-reduced-motion: reduce)"
        ).matches;

        if (reduceMotion) {
            document.querySelectorAll(".counter").forEach(function (counter) {
                counter.textContent = counter.dataset.count || "0";
            });
            return;
        }

        // LENIS SMOOTH SCROLL
        if (typeof Lenis !== "undefined") {

            const lenis = new Lenis({
                duration: 1.1,
                smoothWheel: true
            });

            function raf(time) {
                lenis.raf(time);
                requestAnimationFrame(raf);
            }

            requestAnimationFrame(raf);
        }

        // GSAP ENTRANCE ANIMATIONS
        if (typeof gsap !== "undefined") {

            gsap.from(".sidebar .brand", {
                opacity: 0,
                x: -15,
                duration: 0.7,
                ease: "power2.out"
            });

            gsap.from(".welcome-banner", {
                opacity: 0,
                y: 25,
                duration: 0.8,
                delay: 0.15,
                ease: "power3.out"
            });

            gsap.from(".reveal", {
                opacity: 0,
                y: 22,
                duration: 0.7,
                stagger: 0.1,
                delay: 0.25,
                ease: "power3.out"
            });

            // ANIMATED STAT COUNTERS
            document.querySelectorAll(".counter").forEach(function (counter) {

                const target = Number(counter.dataset.count) || 0;

                const counterValue = { value: 0 };

                gsap.to(counterValue, {
                    value: target,
                    duration: 1.4,
                    delay: 0.5,
                    ease: "power2.out",

                    onUpdate: function () {
                        counter.textContent = Math.round(counterValue.value);
                    }

                });

            });

        } else {

            // Fallback if GSAP is unavailable
            document.querySelectorAll(".counter").forEach(function (counter) {
                counter.textContent = counter.dataset.count || "0";
            });

        }

    });

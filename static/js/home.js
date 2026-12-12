    gsap.registerPlugin(ScrollTrigger);

    const reduceMotion = window.matchMedia(
        "(prefers-reduced-motion: reduce)"
    ).matches;

    if (reduceMotion) {
        document.querySelectorAll(
            ".hero-animate, .lifecycle-item"
        ).forEach((element) => {
            element.style.opacity = "1";
            element.style.transform = "none";
        });

        const path = document.querySelector("#journey-path");
        path.style.strokeDashoffset = "0";
    } else {
        // Lenis + ScrollTrigger integration
        const lenis = new Lenis({
            duration: 1.1,
            smoothWheel: true,
            wheelMultiplier: 0.9
        });

        lenis.on("scroll", ScrollTrigger.update);

        gsap.ticker.add((time) => {
            lenis.raf(time * 1000);
        });

        gsap.ticker.lagSmoothing(0);

        // Hero entrance
        gsap.from(".hero-animate", {
            y: 42,
            opacity: 0,
            duration: 1,
            stagger: 0.14,
            ease: "power3.out",
            delay: 0.15
        });

        // Prepare the SVG path for a true scroll-drawn effect
        const journeyPath = document.querySelector("#journey-path");
        const pathLength = journeyPath.getTotalLength();

        gsap.set(journeyPath, {
            strokeDasharray: pathLength,
            strokeDashoffset: pathLength
        });

        const storySteps = [
            "01 / PURCHASE REGISTERED",
            "02 / RECEIPT STORED",
            "03 / WARRANTY MONITORED",
            "04 / SERVICE RECORDED",
            "05 / PEACE OF MIND"
        ];

        const storyStep = document.querySelector("#story-step");

        // Desktop: pin the story panel while the line draws.
        // Mobile: keep natural scrolling and draw the line in view.
        const mm = gsap.matchMedia();

        mm.add("(min-width: 801px)", () => {
            const storyTimeline = gsap.timeline({
                scrollTrigger: {
                    trigger: ".story",
                    start: "top top",
                    end: "+=1500",
                    scrub: 1,
                    pin: ".story-inner",
                    pinSpacing: true,
                    anticipatePin: 1,
                    invalidateOnRefresh: true
                }
            });

            storyTimeline.to(journeyPath, {
                strokeDashoffset: 0,
                ease: "none",
                duration: 1
            });

            storyTimeline.eventCallback("onUpdate", () => {
                const index = Math.min(
                    storySteps.length - 1,
                    Math.floor(storyTimeline.progress() * storySteps.length)
                );
                storyStep.textContent = storySteps[index];
            });

            return () => {
                storyTimeline.scrollTrigger?.kill();
                storyTimeline.kill();
            };
        });

        mm.add("(max-width: 800px)", () => {
            gsap.to(journeyPath, {
                strokeDashoffset: 0,
                ease: "none",
                scrollTrigger: {
                    trigger: ".story",
                    start: "top 75%",
                    end: "bottom 35%",
                    scrub: 1
                }
            });

            ScrollTrigger.create({
                trigger: ".story",
                start: "top 75%",
                end: "bottom 35%",
                onUpdate: (self) => {
                    const index = Math.min(
                        storySteps.length - 1,
                        Math.floor(self.progress * storySteps.length)
                    );
                    storyStep.textContent = storySteps[index];
                }
            });
        });

        // Feature cards reveal in sequence
        gsap.from(".feature-card", {
            y: 55,
            opacity: 0,
            duration: 0.75,
            stagger: 0.13,
            ease: "power2.out",
            scrollTrigger: {
                trigger: ".feature-grid",
                start: "top 82%"
            }
        });

        // Product lifecycle items illuminate as they enter view
        gsap.utils.toArray(".lifecycle-item").forEach((item) => {
            gsap.to(item, {
                opacity: 1,
                y: 0,
                ease: "none",
                scrollTrigger: {
                    trigger: item,
                    start: "top 82%",
                    end: "top 48%",
                    scrub: true
                }
            });
        });

        // CTA reveal and rising green strip
        gsap.from(".cta > *:not(.cta-band)", {
            y: 30,
            opacity: 0,
            duration: 0.8,
            stagger: 0.12,
            ease: "power2.out",
            scrollTrigger: {
                trigger: ".cta",
                start: "top 75%"
            }
        });

        gsap.to(".cta-band", {
            y: 0,
            duration: 0.9,
            ease: "power3.out",
            scrollTrigger: {
                trigger: ".cta",
                start: "top 80%"
            }
        });

        window.addEventListener("load", () => {
            ScrollTrigger.refresh();
        });

        window.addEventListener("resize", () => {
            ScrollTrigger.refresh();
        });
    }

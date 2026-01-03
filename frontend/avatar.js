/**
 * VARIX Talking Avatar - Simplified Frontend Version
 * 
 * Features:
 * - Avatar zoomed to face
 * - Mouth animation when speaking
 * - Integrates with simplified frontend
 */

// Global variables
let scene, camera, renderer, avatar;
let mouthMorph = null;
let mouthAnimationInterval = null;
let synthesis = null;
let currentUtterance = null;

// Avatar GLB URL
const AVATAR_URL = '/assets/avatars/avatar.glb';

/**
 * Initialize Three.js scene - zoomed to face
 */
async function initScene() {
    console.log('Initializing Three.js scene...');
    
    if (typeof THREE === 'undefined') {
        console.error('ERROR: Three.js not loaded!');
        return;
    }
    
    scene = new THREE.Scene();
    scene.background = null; // Transparent background
    console.log('✓ Scene created');
    
    // Camera positioned to show face only - ZOOMED IN
    camera = new THREE.PerspectiveCamera(
        30, // Narrow FOV for close-up
        1, // Square aspect ratio
        0.1,
        1000
    );
    // Position camera close for face close-up
    camera.position.set(0, 1.7, 0.6); // Close Z position for zoom
    camera.lookAt(0, 1.65, 0); // Look at face level
    console.log('✓ Camera created and positioned for face zoom');
    
    renderer = new THREE.WebGLRenderer({ 
        antialias: true,
        alpha: true
    });
    renderer.setClearColor(0x000000, 0);
    renderer.setSize(500, 500); // Match avatar container size
    renderer.setPixelRatio(window.devicePixelRatio);
    
    // Append renderer canvas to container
    const avatarContainer = document.getElementById('avatar-canvas-container');
    if (!avatarContainer) {
        console.error('ERROR: avatar-canvas-container not found!');
        return;
    }
    
    avatarContainer.appendChild(renderer.domElement);
    console.log('✓ Renderer canvas appended');
    
    // Styling
    renderer.domElement.style.width = '100%';
    renderer.domElement.style.height = '100%';
    renderer.domElement.style.display = 'block';
    
    // Add lights
    const ambientLight = new THREE.AmbientLight(0xffffff, 0.8);
    scene.add(ambientLight);
    
    const directionalLight = new THREE.DirectionalLight(0xffffff, 1.0);
    directionalLight.position.set(2, 5, 3);
    scene.add(directionalLight);
    
    const fillLight = new THREE.DirectionalLight(0xffffff, 0.4);
    fillLight.position.set(-2, 3, -2);
    scene.add(fillLight);
    
    console.log('✓ Lights added');
}

/**
 * Load avatar GLB model
 */
function loadAvatar() {
    console.log('Loading avatar...');
    
    if (typeof THREE === 'undefined' || typeof THREE.GLTFLoader === 'undefined') {
        console.error('ERROR: Three.js or GLTFLoader not loaded!');
        return;
    }
    
    const loader = new THREE.GLTFLoader();
    
    loader.load(
        AVATAR_URL,
        function(gltf) {
            console.log('✓ Avatar GLB loaded');
            
            avatar = gltf.scene;
            scene.add(avatar);
            
            avatar.position.set(0, 0, 0);
            avatar.visible = true;
            
            // Find mouth morph target
            findMouthMorph(avatar);
            
            console.log('✓ Avatar added to scene');
        },
        function(progress) {
            if (progress.lengthComputable) {
                const percent = (progress.loaded / progress.total * 100).toFixed(0);
                console.log('Loading avatar...', percent + '%');
            }
        },
        function(error) {
            console.error('✗ Error loading avatar:', error);
        }
    );
}

/**
 * Find mouth morph target
 */
function findMouthMorph(object) {
    object.traverse(function(child) {
        if (child.isMesh && child.morphTargetDictionary) {
            const mouthNames = [
                'mouthOpen', 'viseme_aa', 'viseme_O', 'viseme_U',
                'mouthSmile', 'Aaa', 'Oh', 'Ih', 'viseme_aa'
            ];
            
            for (let name of mouthNames) {
                if (child.morphTargetDictionary[name] !== undefined) {
                    mouthMorph = {
                        mesh: child,
                        index: child.morphTargetDictionary[name],
                        name: name
                    };
                    console.log('Found mouth morph target:', name);
                    return;
                }
            }
            
            if (!mouthMorph && Object.keys(child.morphTargetDictionary).length > 0) {
                const firstKey = Object.keys(child.morphTargetDictionary)[0];
                mouthMorph = {
                    mesh: child,
                    index: child.morphTargetDictionary[firstKey],
                    name: firstKey
                };
                console.log('Using first morph target:', firstKey);
            }
        }
    });
}

/**
 * Set mouth open amount (0 = closed, 1 = open)
 */
function setMouthOpen(amount) {
    if (mouthMorph && mouthMorph.mesh.morphTargetInfluences) {
        mouthMorph.mesh.morphTargetInfluences[mouthMorph.index] = Math.max(0, Math.min(1, amount));
    }
}

/**
 * Start mouth animation
 */
function startMouthAnimation() {
    if (!mouthMorph) return;
    
    if (mouthAnimationInterval) {
        clearInterval(mouthAnimationInterval);
    }
    
    let mouthOpen = false;
    mouthAnimationInterval = setInterval(function() {
        mouthOpen = !mouthOpen;
        setMouthOpen(mouthOpen ? 0.7 : 0.15);
    }, 120);
}

/**
 * Stop mouth animation
 */
function stopMouthAnimation() {
    if (mouthAnimationInterval) {
        clearInterval(mouthAnimationInterval);
        mouthAnimationInterval = null;
    }
    setMouthOpen(0);
}

/**
 * Speak response text and animate mouth
 * This function is called from the main HTML script
 */
function speakResponse(text) {
    if (!text || !text.trim()) return;
    
    if (!synthesis && 'speechSynthesis' in window) {
        synthesis = window.speechSynthesis;
    }
    
    if (!synthesis) {
        console.warn('Speech synthesis not supported');
        const duration = Math.max(2000, text.length * 50);
        animateMouthTalking(duration);
        return;
    }
    
    // Stop any current speech
    if (currentUtterance) {
        synthesis.cancel();
    }
    
    // Create new utterance
    currentUtterance = new SpeechSynthesisUtterance(text);
    currentUtterance.rate = 1.0;
    currentUtterance.pitch = 1.0;
    currentUtterance.volume = 1.0;
    
    // Start mouth animation when speech starts
    currentUtterance.onstart = function() {
        console.log('Speech started');
        startMouthAnimation();
    };
    
    // Stop mouth animation when speech ends
    currentUtterance.onend = function() {
        console.log('Speech ended');
        stopMouthAnimation();
        currentUtterance = null;
    };
    
    currentUtterance.onerror = function(event) {
        console.error('Speech synthesis error:', event);
        stopMouthAnimation();
        currentUtterance = null;
    };
    
    try {
        synthesis.speak(currentUtterance);
    } catch (error) {
        console.error('Error calling synthesis.speak:', error);
        const duration = Math.max(2000, text.length * 50);
        animateMouthTalking(duration);
    }
}

/**
 * Animate mouth while talking (fallback method)
 */
function animateMouthTalking(duration = 3000) {
    if (!mouthMorph) return;
    
    let mouthOpen = false;
    const startTime = Date.now();
    
    function animate() {
        const elapsed = Date.now() - startTime;
        
        if (elapsed < duration) {
            mouthOpen = !mouthOpen;
            setMouthOpen(mouthOpen ? 0.7 : 0.15);
            setTimeout(animate, 120);
        } else {
            setMouthOpen(0);
        }
    }
    
    animate();
}

/**
 * Animation loop
 */
function animate() {
    requestAnimationFrame(animate);
    
    if (renderer && scene && camera) {
        renderer.render(scene, camera);
    }
}

/**
 * Handle window resize
 */
function onWindowResize() {
    if (camera && renderer) {
        camera.aspect = 1; // Keep square aspect
        camera.updateProjectionMatrix();
        renderer.setSize(500, 500);
    }
}

/**
 * Initialize everything
 */
async function init() {
    console.log('Initializing VARIX Avatar...');
    
    await initScene();
    
    // Initialize speech synthesis
    if ('speechSynthesis' in window) {
        synthesis = window.speechSynthesis;
        console.log('Speech synthesis available');
    }
    
    // Load avatar
    setTimeout(() => {
        loadAvatar();
    }, 100);
    
    // Start animation loop
    animate();
    window.addEventListener('resize', onWindowResize);
    
    return Promise.resolve();
}

// Export functions for use in HTML
window.speakResponse = speakResponse;
window.startMouthAnimation = startMouthAnimation;
window.stopMouthAnimation = stopMouthAnimation;

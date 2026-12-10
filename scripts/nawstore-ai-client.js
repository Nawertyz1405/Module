/*
 * NawStore Locket image client. Calls the NawStore backend; no API key is used here.
 * Backend URL and app token are baked in; the user configures nothing.
 * Missing configuration or a failed backend call leaves the original request intact.
 * Surge API reference: https://manual.nssurge.com/scripting/api.html
 * Request result: https://manual.nssurge.com/scripting/http-request.html
 * Shadowrocket/iPhone compatibility still requires an actual device test.
 */
(function () {
    var finished = false;
    var watchdog;
    // === NawStore configuration (edit only if you self-host the backend) ===
    var BACKEND_ORIGIN = "https://naw-locket-photobooth.onrender.com";
    var BOOTH_CARDS = "https://raw.githubusercontent.com/nguyenngan1405/Locket-Gold/main/assets/booth/";
    // <nawstore-locked>
    var NAW_LOCKED = {"nws_c_vip_ngoaile": "fae369910202cbf55a50a8c7a6a59958d2449bd531c8236dbe7f454563ca3397", "nws_c_vip_duo": "5dcafccd917f165cdd2ff785eb158b376063ee5fe40e4a3992b84a3789325ffc", "nws_c_vip_trio": "0254a53a0f1b832cb247b85d6e312c8e955e0bb46602fbd46b80395cff14e744", "nws_c_vip_quad": "0b53ee6358c523b482f740dab31e926aee92a817596ff67ec05305228f02dc12", "nws_c_vip_pearl": "1325d6379a97d019214fed23b30a5cf5b18adca8a92f37ae528e416e5c7e22d0", "nws_c_vip_heart": "d22997a6bf1907807dc3880d129347fd3c410619b0cddf8ddba04e63ecfc9dc8"};
    var NAW_ALLOWED = ["nawertyz", "hiimi"];
    // </nawstore-locked>
    var APP_TOKEN = "17S2MZRblQU9OKoCNmNQebBdNwKxEozV";
    var endpointPattern = /^https:\/\/(?:api\.locketcamera\.com|us-central1-locket-4252a\.cloudfunctions\.net)\/generateFilteredImage\/?(?:\?[^#]*)?$/i;
    var imageFields = ["imageUrl", "image_url", "inputUrl", "input_url", "url", "downloadUrl", "download_url"];
    // Optional arrays are our composition API contract, not a verified native capture format.
    var imageArrayFields = ["imageUrls", "image_urls", "inputUrls", "input_urls"];
    // Self-contained preset data derived from references/hakaiz-ai-catalog.json and
    // dtuandzxyz/Locket-Filter-Module js/locket_pb_req.js at 9c2ea58aaea3f6d9258b60d3cf1621ea6a4ccdce.
    // Missing source prompts use explicit editing instructions, never symbolic IDs.
    var prompts = {
        "rose_flower": "Show the person in the photo with the exact same pose and background, but have them with a single rose in their mouth. If no person is present in the input, do not add anything to the output.",
        "shrek_ogre": "Show the person in the photo with the exact same pose and background, but transform them into Shrek with rounded ears, and rustic clothing while preserving the pose. Keep their hairstyle, but make it look natural in the Shrek style.",
        "superhero_cape": "Show the person in the photo with the exact same pose and background, but suit them up like a superhero in a blue and red outfit with a flowing cape while keeping their pose and framing identical.",
        "spooky_ghost": "Show the person in the photo with the exact same pose, expression, and background, but subtly insert a realistic-looking ghost somewhere in the background. If no person is present, do not add any people to the output.",
        "pirate_hat": "Show the person in the photo with the exact same pose and background, but dress them like a pirate from Pirates of the Caribbean while keeping their pose and facial expression identical.",
        "volcano_lava": "Show the person in the photo with the exact same pose, background, and facial expression, but replace the ground with molten lava, glowing magma cracks, and volcanic sparks while keeping them rooted to the spot. If no face is present, do not show any people in the output, only ever show people who were in the original input image.",
        "rain_storm": "Retain the exact pose, facial features, distance, and background from the original image. Dress the subject as a character from the Wuthering Heights movie.\n\nFor Men: Dress them in the Jacob Elordi style with matching hair and outfit.\n\nFor Women: Dress them in the Margot Robbie style: A dramatic, historical-inspired red gown with a high-gloss, lacquered red skirt that is extremely voluminous and structured, forming a full bell shape from the waist down if that part is visible in the initial image. The skirt looks stiff and reflective, almost like polished vinyl. The bodice is corset-style, fitted tightly to the torso in the same glossy red material, with thin shoulder straps, a wide scoop rounded neckline, and the dress cinching the waist and creating a structured, corset-inspired silhouette WITHOUT visible boning, lacing or busks, and featuring a sheer billowing white long puffed sleeve shirt worn underneath with a scooped neckline for the white undershirt peeking out from behind the dress.\n\nConstraints: Do not modify the person's physical features, body shape, or positioning. Keep the framing and background 100% unchanged. If no person is present, return the image unaltered. Do not include Jacob Elordi or Margot Robbie themselves in the output image.",
        "fortnite_llama": "Show the person in the photo with the exact same pose, expression, and background, but make the entire scene look like it was rendered inside a video game, similar to the style of Fortnite. Show no extra overlays or text on top of the photo. If no person is present, do not add any people to the output.",
        "watercolor_art": "Show the person in the photo with the exact same pose, expression, and background, but render the entire scene as a watercolor painting with flowing brush strokes. If no person is present, do not add any people to the output.",
        "golden_hour": "Show the person in the photo with the exact same pose, expression, and background, but make the scene look like it was captured during peak golden hour with warm sunlight and long shadows. If no person is present, do not add any people to the output.",
        "jungle_leaf": "Show the person in the photo with the exact same pose, background, and facial expression, but with their background surroundings overgrown with plants in a seamless way. The person and their background should remain in the same positions. If no face is present, do not show any people in the output, only ever show people who were in the original input image.",
        "cute_zombie": "Show the person in the photo with the exact same pose and background, but turn them into a zombie while keeping their pose and expression identical.",
        "fireworks": "Show the person in the photo with the exact same pose and background, but fill the scene with fireworks exploding in the night sky and reflecting colorful light onto the subject. Ensure the person is in the exact same pose and positioning within the frame. If no face is present, do not show any people in the output, only ever show people who were in the original input image.",
        "new_year_2026": "Show the person in the photo with the exact same pose and background, but have them wearing decorative glasses that say Happy New Year 2026. Ensure the person is in the exact same pose and positioning within the frame. If no face is present, do not show any people in the output, only ever show people who were in the original input image.",
        "harry_potter": "Show the person in the photo with the exact same pose and background, but show them as a character from Harry Potter wearing a robe of one of the four houes. Keep the pose and framing identical and do not change the background.",
        "minecraft": "Show the person in the photo with the exact same pose, expression, and background, but make everything in the scene look like it was created from Minecraft-style blocks and show people as Minecraft characters. If no person is present, do not add any people to the output.",
        "fire_flame": "Show the persons in the photo with the exact same pose and background, but with a dramatic theatrical flame effect appearing just in front of the subject's face, as if they are performing a fantasy fire-breathing act, captured with a modern iPhone camera look.\n\nThe flame should appear as a staged visual effect, suspended in front of the mouth area without showing fire originating from inside the body. Keep the effect believable and cinematic, with a bright yellow-white core, orange and red edges, subtle motion blur, and gentle heat distortion in the nearby air.\n\nAdd a soft warm glow on nearby facial features and clothing, consistent with the flame's position, while preserving the original lighting of the scene. Do not show burns, smoke inhalation, injury, pain, damage, or distress. Do not alter the person's face, expression, identity, or pose.\n\nKeep the background, framing, depth of field, and image quality identical to the original, with the flame effect appearing as a safe staged performance element captured in-camera. Do not change the overall compsition of the photo, do not add new people to the photo, only show each person in the photo one time.",
        "giant_spider": "Show the person in the photo with the exact same pose, expression, and background, but place a realistic spider perched on them somewhere, such as their shoulder or head. If no person is present, do not add any people to the output.",
        "ocean_underwater": "Show the person in the photo with the exact same pose, background, and facial expression, but as if them and their surrounding environment was underwater. If no face is present, do not show any people in the output, only ever show people who were in the original input image.",
        "ufo_alien": "Show the person in the photo with the exact same pose and background, but show a subtle UFO hovering in the sky or an alien somewhere hidden somewhere in the user's background. If no face is present, do not show any people in the output, only ever show people who were in the original input image.",
        "disco_lights": "Show the persons in the photo with the exact same pose and background, but with disco-style lighting effects cast across the scene, captured with a modern iPhone camera look.\n\nAdd dynamic, multicolored disco light patterns projected onto the subject and background, including soft circular light spots and scattered beams in colors like red, blue, green, and purple. The lights should appear as if coming from an off-camera rotating disco ball or party light, with varying intensity and size across the frame.\n\nEnsure the light spots wrap naturally over the contours of the face, clothing, and environment, slightly warping with surface curvature. Some lights can appear sharper while others are softly diffused depending on depth of field and distance. Include subtle motion blur or variation in brightness to suggest movement without overwhelming the image.\n\nThe lighting should interact realistically with the existing scene, blending with the original light sources rather than replacing them. Maintain proper shadow behavior and avoid flattening the subject.\n\nApply modern iPhone camera characteristics across the entire image: natural HDR, crisp subject detail, balanced highlights and shadows, and slightly vibrant but realistic colors. The disco lights should inherit this same processing so they feel captured in-camera.\n\nDo not alter the person’s face, expression, identity, or pose. Keep the background, framing, depth of field, and image quality exactly the same, with the lighting effect appearing as a natural part of the scene. Do not change the overall compsition of the photo, do not add new people to the photo, only show each person in the photo one time.",
        "influencer": "Show the persons in the photo with the exact same pose and background, but with a hyperbolic \"influencer\" makeup look applied to the face, captured with a modern iPhone camera look.\n\nEnhance the eyebrows so they appear highly sculpted and precisely shaped, with sharp definition and fuller density while preserving the original eyebrow placement and bone structure. The brows should have clean edges, slightly darker pigment, and visible individual hair strokes so they look groomed rather than painted.\n\nAdd long, dramatic fake eyelashes that extend outward and upward from the natural lash line. The lashes should appear thick and layered with subtle tapering at the ends, curving naturally with the eyelid and casting faint shadows onto the upper cheek area.\n\nEnhance the lips with a glossy finish and visibly enlarged lip volume, resembling cosmetic lip injections. The lips should appear fuller and more plump while maintaining the person's original lip shape and proportions. Add natural specular highlights and reflective gloss texture across the surface to create a shiny appearance, with slight light reflections consistent with the scene.\n\nAll enhancements should remain confined strictly to the facial features. Do not alter the overall head size, face shape, or identity. Preserve natural skin texture, pores, and lighting so the makeup integrates realistically with the environment.\n\nApply modern iPhone camera characteristics across the entire image: natural HDR, crisp facial detail, balanced highlights and shadows, and slightly vibrant but realistic colors. The enhancements should inherit this same processing so they feel captured in-camera.\n\nKeep the background, pose, framing, depth of field, and image quality exactly the same. Do not change the overall compsition of the photo, do not add new people to the photo, only show each person in the photo one time.",
        "princess": "Show the person in the photo with the exact same pose and background, but portray them as a prince charming or a beautiful princess from a fairytale.",
        "looks_maxxing": "Give the people an exaggerated fashion-model look with a defined jawline, prominent cheekbones and groomed eyebrows. Preserve their identity, pose, framing and original background.",
        "beard": "Show the persons in the photo with the exact same pose and background, but with a full, full-length beard added to the face, captured with a modern iPhone camera look.\n\nGenerate a dense, natural beard that covers the cheeks, jawline, chin, and connects to the mustache, extending to a full length appropriate to the subject's proportions (ranging from medium-full to longer, but not exaggerated beyond realism). The beard should match the subject's existing hair color exactly, including undertones, and reflect their natural hair type (straight, wavy, or curly). Ensure consistent density variation, with slightly lighter growth on the upper cheeks and fuller density along the jaw and chin.\n\nThe beard should grow from the natural follicle pattern of the face, following realistic growth directions and contours. Include subtle variation in strand thickness, length, and color for realism, along with natural tapering at the edges. The mustache should integrate seamlessly with the beard, resting naturally over the upper lip without obscuring it excessively unless consistent with realistic growth.\n\nEnsure the beard conforms to the face without altering facial structure, jaw size, or head proportions. Maintain the exact silhouette of the face aside from the added hair volume. Add soft shadows within the beard and where it meets the skin to create depth, and include subtle highlights where light hits the hair.\n\nPreserve skin texture at the edges and beneath thinner areas of the beard. Ensure lighting, color, and depth match the original scene so the beard appears naturally present.\n\nApply modern iPhone camera characteristics across the entire image: natural HDR, crisp detail, balanced highlights and shadows, and true-to-life but slightly vibrant colors.\n\nDo not alter the subject's face, expression, identity, or pose. Keep the background, framing, depth of field, and image quality exactly the same, with the beard appearing as if it were naturally grown. Do not change the overall compsition of the photo, do not add new people to the photo, only show each person in the photo one time.",
        "slimed": "Show the persons in the photo with the exact same pose and background, but with thick green Nickelodeon-style slime being poured and splashing throughout the scene, captured with a modern iPhone camera look.\n\nAdd viscous, glossy green slime cascading from above, interacting naturally with gravity and the subject’s position. The slime should have a semi-translucent, gel-like consistency with varying thickness, forming drips, strands, and splashes as it makes contact with the subject and nearby surfaces. Allow the slime to accumulate realistically on horizontal surfaces such as shoulders, head, and any visible objects, with uneven pooling and slow drips forming.\n\nEnsure the slime conforms tightly to the subject where it touches, wrapping over contours of the face, hair, and clothing without altering underlying structure. Include small splatter droplets suspended mid-air at different depths, with some slightly motion-blurred to convey movement.\n\nLighting should interact strongly with the slime’s glossy surface, producing bright specular highlights and subtle internal scattering, while still matching the scene’s original light direction and intensity. Shadows should deepen slightly beneath thicker accumulations.\n\nApply modern iPhone camera characteristics across the entire image: natural HDR, crisp subject detail, slightly enhanced contrast, and true-to-life but subtly vibrant greens that remain believable. The slime should inherit the same processing so it feels captured in-camera.\n\nDo not alter the person’s face, expression, identity, or pose. Keep the background, framing, depth of field, and image quality exactly the same, with the slime appearing as a natural, in-camera event. Do not change the overall compsition of the photo, do not add new people to the photo, only show each person in the photo one time.",
        "cowboy_cowgirl": "Show the persons in the photo with the exact same pose and background, but with subjects dressed in Western attire appropriate to each person, captured with a modern iPhone camera look.\n\nIf a person is a woman, replace that person's clothing with cowgirl-style clothing made from white cowhide with natural brown spots. The outfit should include a cowhide cowgirl hat with the same white-and-brown spotted pattern, a fitted cowhide vest or jacket, and coordinating Western-style clothing that fits naturally to the body. The cowhide texture should show realistic hair-on-hide patterning with slight irregularity in the brown patches. The hat should sit naturally on the head without altering the hairline or head shape.\n\nIf a person is a man, replace that person's clothing with classic cowboy attire. Include a traditional brown cowboy hat made from felt or leather, worn naturally on the head. Pair it with Western-style clothing such as a button-up shirt, cowboy jacket or vest, and appropriate Western textures. The hat should follow the head's shape and lighting realistically.\n\nApply the appropriate styling independently to each person in the photo based on that person's gender presentation. Do not combine multiple looks onto the same person.\n\nEnsure all clothing materials respond to the scene's lighting with natural highlights, shadows, and texture. Cowhide surfaces should have subtle directional texture and pattern variation, while hats and fabrics should show realistic folds and structure consistent with the subject's pose.\n\nApply modern iPhone camera characteristics across the entire image: natural HDR, crisp detail, balanced highlights and shadows, and true-to-life but slightly vibrant colors so the clothing appears captured in-camera.\n\nDo not alter the subjects' faces, expressions, identities, or head proportions. Keep the background, pose, framing, depth of field, and image quality exactly the same. Do not create a split-screen, collage, side-by-side layout, duplicated frame, or any multi-panel composition. The result must remain a single continuous photo. Do not change the overall compsition of the photo, do not add new people to the photo, only show each person in the photo one time.",
        "clown": "Show the persons in the photo with the exact same pose and background, but styled as clowns, captured with a modern iPhone camera look.\n\nAdd a multicolored clown wig composed of bright, fluffy curls in colors such as red, blue, yellow, and green. The wig should appear soft and voluminous with natural curl variation. It should sit naturally on the head without changing the underlying head shape or hairline.\n\nPlace a classic round clown nose on the subject’s nose. The nose should be bright red with a slightly matte rubber texture and soft specular highlights consistent with the scene’s lighting. It should fit naturally over the nose with a faint contact shadow where it meets the skin.\n\nReplace the subject’s clothing with a clown costume featuring bright, playful colors and soft fabric textures. The costume can include bold multicolored panels, oversized buttons, and loose-fitting sleeves or ruffles. The fabric should drape naturally with realistic folds and movement based on the subject’s posture.\n\nEnsure the wig, nose, and costume all interact realistically with the lighting and environment, with proper highlights, shadows, and depth.\n\nApply modern iPhone camera characteristics across the entire image: natural HDR, crisp detail, balanced highlights and shadows, and slightly vibrant but realistic colors so the costume appears captured in-camera.\n\nDo not alter the subject’s face, expression, identity, pose, or background. Keep the framing, depth of field, and image quality exactly the same. Do not change the overall compsition of the photo, do not add new people to the photo, only show each person in the photo one time.",
        "tatted": "Show the persons in the photo with the exact same pose and background, but with face tattoos applied, captured with a modern iPhone camera look.\n\nAdd a forehead tattoo that reads \"Locket\" in an Old English / blackletter-style font. The text should be centered horizontally across the forehead, following the natural curvature of the skin. The lettering should be dark (black or very dark ink), with sharp edges, slight ink spread, and subtle skin absorption so it appears embedded in the skin rather than overlaid. Maintain slight distortion based on the curvature of the forehead and facial expression.\n\nOn the subject's right cheek (viewer's left if facing forward), place a small heart tattoo in the position where a teardrop tattoo would typically sit, just below the outer corner of the eye. The heart should be simple, clean-lined, and filled or slightly shaded, with natural ink softness at the edges.\n\nEnsure both tattoos integrate realistically with the skin, preserving pores, texture, and underlying highlights and shadows. The tattoos should not appear overly crisp or floating, and should follow the lighting of the scene with subtle fading where light hits more strongly.\n\nDo not alter the subject's face shape, expression, identity, or proportions. Keep the background, pose, framing, depth of field, and image quality exactly the same.\n\nApply modern iPhone camera characteristics across the entire image: natural HDR, crisp detail, balanced highlights and shadows, and true-to-life but slightly vibrant colors, so the tattoos appear naturally captured in-camera. Do not change the overall compsition of the photo, do not add new people to the photo, only show each person in the photo one time.",
        "bye_brows": "Show the persons in the photo with the exact same pose and background, but with only the eyebrow hair removed.\n\nRemove all visible eyebrow hair strictly within the natural eyebrow region, without altering any surrounding areas. The shape, size, and silhouette of the head must remain exactly the same. Do not modify or remove any hair on the scalp, hairline, eyelashes, or facial hair outside of the eyebrows.\n\nPreserve the natural brow ridge and skin beneath, showing realistic skin texture with fine pores and subtle tonal variation where the eyebrows were. Avoid overly smooth or blurred skin. Include very faint follicle shading or slight discoloration to maintain realism, but no visible hairs.\n\nEnsure lighting, shadows, and color match the original image exactly, with no new shading that would imply structural changes. Do not alter facial proportions, expression, or identity in any way.\n\nKeep the background, pose, framing, depth of field, and image quality identical to the original, with the only change being the absence of eyebrow hair. Do not change the overall compsition of the photo, do not add new people to the photo, only show each person in the photo one time.",
        "bowling_ball": "Show the persons in the photo with the exact same pose and background, but with a completely bald head.\n\nRemove all scalp hair while strictly preserving the original head shape, size, and silhouette. Do not expand, round, or alter the contour of the skull in any way. The hairline should be cleanly removed, revealing the natural scalp beneath, with the same proportions as the original head.\n\nThe scalp should appear smooth and clean with realistic skin texture, including fine pores and subtle tonal variation. Add a gentle, natural sheen to the scalp, with soft specular highlights that follow the lighting direction of the scene, giving a slightly shiny appearance without looking wet or overly reflective. Ensure highlights fall naturally along the curvature of the head and do not introduce artificial brightness.\n\nMaintain accurate shadowing around the head and where hair previously cast subtle shadows, adjusting only as needed to reflect the absence of hair while keeping the overall lighting consistent.\n\nDo not alter the person’s face, expression, or identity. Do not modify eyebrows, eyelashes, or any other facial hair unless already absent. Keep the background, pose, framing, depth of field, and image quality exactly the same, with the bald head appearing as if it were originally captured. Do not change the overall compsition of the photo, do not add new people to the photo, only show each person in the photo one time.",
        "blonde_bleached": "Show the persons in the photo with the exact same pose and background, but with a buzzed and bleached hairstyle.\n\nThe hair should be cut extremely close to the scalp (short buzz cut, nearly stubble length), clearly following the true contour of the skull. Do not add any additional volume or thickness that would expand the silhouette of the head. The outer edge of the head shape must remain identical to the original image, with no enlargement or rounding. The hair should read as a thin layer of texture on top of the existing scalp, not as a separate mass.\n\nThe color should be a clean, bleached blonde with slightly warm undertones, with subtle tonal variation across the scalp to maintain realism. Preserve visible scalp underneath the hair, with fine, short hair grain that blends seamlessly into the skin. Include slight natural irregularity in density and tone so it does not appear flat or painted on.\n\nEnsure lighting behaves consistently with the original image, with very soft highlights across the top of the scalp and gentle falloff along the sides, without introducing new shadow shapes that would imply added volume. Maintain accurate skin texture, pores, and natural variation.\n\nDo not alter the person’s face, expression, hairline position, or head proportions in any way. Keep the background, pose, framing, depth of field, and image quality exactly the same, with the hairstyle appearing as if it were originally captured. Do not change the overall compsition of the photo, do not add new people to the photo, only show each person in the photo one time.",
        "bob_cut": "Show the persons in the photo with the exact same pose and background, but with their hair cut into a bob hairstyle, captured with a modern iPhone camera look.\n\nTransform the hair into a chin-length bob cut that frames the face evenly on both sides. The cut should follow a clean horizontal line around the jaw area, with slight inward curvature at the ends. Maintain the subject's original hair type, whether straight, wavy, or curly, preserving its natural texture, density, and movement rather than forcing a different style.\n\nKeep the original hairline, parting, and color exactly the same. Only adjust the length and shape to achieve the bob. Ensure the volume remains realistic and does not enlarge the head shape. The silhouette of the head should stay consistent, with the bob sitting naturally against it.\n\nAdd subtle layering or softness at the ends so the cut does not appear overly blunt or artificial. Include natural strand variation, slight flyaways, and realistic edge detail.\n\nEnsure lighting interacts naturally with the hair, with highlights and shadows consistent with the scene. Preserve depth and texture so the hair appears physically present.\n\nApply modern iPhone camera characteristics across the entire image: natural HDR, crisp detail, balanced highlights and shadows, and true-to-life but slightly vibrant colors.\n\nDo not alter the subject's face, expression, identity, or pose. Keep the background, framing, depth of field, and image quality exactly the same, with the hairstyle appearing as if it were naturally worn during capture. Do not change the overall compsition of the photo, do not add new people to the photo, only show each person in the photo one time.",
        "mohawk": "Show the persons in the photo with the exact same pose and background, but with a mohawk hairstyle featuring shaved sides and a raised center strip, captured with a modern iPhone camera look.\n\nShave the hair on both sides of the head cleanly and closely to the scalp, following the natural head contour without changing the head shape or size. The shaved areas should show subtle scalp texture and natural tonal variation, with soft lighting and no added volume.\n\nIn the center, create a defined strip of longer hair running from the forehead to the back of the head. Style this strip upward so it stands raised and structured, with height and shape appropriate to the subject's original hair type. If the hair is straight, it should appear slicked up and slightly spiked with natural separation and light hold. If the hair is wavy or curly, preserve that texture in the raised section with volume and definition rather than forcing it straight.\n\nEnsure the hairline remains exactly the same and the silhouette of the head is not enlarged beyond the natural volume of the styled center strip. Add subtle flyaways and strand variation for realism.\n\nLighting should interact naturally with the hair, with highlights on the raised center and softer tones on the shaved sides. Maintain realistic shadows and depth consistent with the original scene.\n\nApply modern iPhone camera characteristics across the entire image: natural HDR, crisp detail, balanced highlights and shadows, and true-to-life but slightly vibrant colors.\n\nDo not alter the subject's face, expression, identity, or pose. Keep the background, framing, depth of field, and image quality exactly the same, with the hairstyle appearing as if it were naturally styled during capture. Do not change the overall compsition of the photo, do not add new people to the photo, only show each person in the photo one time.",
        "braces": "Show the persons in the photo with the exact same pose and background, but with multicolored braces visible on their teeth, captured with a modern iPhone camera look.\n\nIf the subject's teeth are already visible, add orthodontic braces to the upper teeth (and lower teeth if visible). The braces should include small metallic brackets bonded to each tooth, connected by a thin archwire. Each bracket should have colored elastic bands in a variety of hues (such as red, blue, green, yellow, purple), arranged in a mixed, non-uniform pattern for a playful look.\n\nIf the subject is not already smiling with visible teeth, adjust only the mouth expression to a natural, slight smile that reveals the teeth so the braces are clearly visible. Do not alter the rest of the facial expression or facial structure beyond what is necessary to reveal the teeth.\n\nEnsure the braces integrate realistically with the teeth, with proper reflections on the metal brackets and subtle translucency in the colored bands. Lighting inside the mouth should remain consistent with the scene, with natural shadowing and highlights.\n\nPreserve the subject's identity, face shape, and proportions exactly. Do not enlarge or distort the mouth, teeth, or head. Maintain natural skin texture and surrounding facial features.\n\nApply modern iPhone camera characteristics across the entire image: natural HDR, crisp detail, balanced highlights and shadows, and true-to-life but slightly vibrant colors.\n\nKeep the background, pose, framing, depth of field, and image quality exactly the same, with the braces appearing as a natural, in-camera detail. Do not change the overall compsition of the photo, do not add new people to the photo, only show each person in the photo one time.",
        "flower_crown": "Show the persons in the photo with the exact same pose and background, but wearing a mixed wildflower crown.\n\nThe crown should be composed of a natural assortment of small wildflowers and greenery, including varied shapes and colors such as soft whites, yellows, purples, pinks, and light blues. Include delicate leaves and thin stems woven together into a slightly irregular, hand-made arrangement rather than a perfectly uniform band.\n\nPosition the crown so it rests naturally on top of the head, following the exact contour of the hair without altering the hairline, volume, or head shape. The flowers should sit lightly against the hair, with slight compression where they make contact and small overlaps between petals and strands for realism.\n\nEnsure the materials respond to the scene's lighting, with soft highlights on petals and subtle shadowing beneath the crown where it meets the hair. Colors should feel slightly varied and organic, not overly saturated or artificial.\n\nDo not change the person's face, expression, or any existing features. Keep the background, pose, framing, depth of field, and image quality exactly the same, with the crown appearing as if it were naturally worn in the original photo. Do not change the overall compsition of the photo, do not add new people to the photo, only show each person in the photo one time.",
        "giraffe": "Show the persons in the photo with the exact same pose and background, but with the subject wearing a giraffe costume, captured with a modern iPhone camera look.\n\nReplace the subject's clothing with a full giraffe costume suit featuring the recognizable giraffe pattern of warm tan fabric with irregular brown patches. The costume should appear soft and plush, like a wearable animal onesie or mascot-style outfit. Ensure the fabric has a slightly fuzzy texture with natural folds and compression consistent with the subject's pose.\n\nInclude a giraffe hood attached to the costume with small giraffe ears and short ossicones (the horn-like structures) on top. The hood should rest naturally on the head without changing the head shape or hairline. The giraffe face portion should sit above the subject's forehead like a costume hood rather than covering the subject's face, leaving the face fully visible.\n\nThe costume should follow the subject's body naturally with realistic fabric draping, wrinkles at joints, and gentle tension across the torso or shoulders depending on the pose. If hands or feet are visible, the costume may extend to matching giraffe-pattern sleeves or coverings, but do not add limbs if they are not present in the original image.\n\nEnsure the costume interacts naturally with the scene's lighting, with soft highlights on the plush fabric and shadows within folds. The giraffe pattern should vary slightly in shape and tone to feel organic rather than repeated.\n\nApply modern iPhone camera characteristics across the entire image: natural HDR, crisp detail, balanced highlights and shadows, and slightly vibrant but realistic colors.\n\nDo not alter the subject's face, expression, identity, or pose. Keep the background, framing, depth of field, and image quality exactly the same, with the costume appearing as if it were worn during capture. Do not change the overall compsition of the photo, do not add new people to the photo, only show each person in the photo one time.",
        "leprechaun": "Show the person in the photo with the exact same pose, framing, expression, and background, but dress them in leprechaun costume: a green top hat with a gold buckle and black band as well as matching outfit. Keep their pose and background identical. Do not change the person’s face, hairstyle, body shape, position in frame, likeness, or facial expression. Do not remove anyone from the original photo. Do not add extra people or limbs. If no person is present, return the image unaltered. Do not change the overall compsition of the photo, do not add new people to the photo, only show each person in the photo one time.",
        "lucky_face": "Show the person in the photo with the exact same pose and background, but add cute, subtle freckles concentrated across the bridge of the nose and upper cheeks. Add small green clover sticker decals on both cheeks (one per cheek), glossy sticker texture with clean edges. Keep the person's likeness, pose, lighting, and background unchanged. Photorealistic, natural skin texture, no extra makeup, no other changes. If no person is present, return the image unaltered. Do not change the overall compsition of the photo, do not add new people to the photo, only show each person in the photo one time.",
        "elf_cutout": "Show the person in the photo with the exact same pose and background, but dressed up as an Elf. Ensure the person is in the exact same pose and positioning within the frame. If no face is present, do not show any people in the output, only ever show people who were in the original input image.",
        "santa_cutout": "Show the person in the photo with the exact same pose and background, but dressed up as Santa Claus. Ensure the person is in the exact same pose and positioning within the frame. If no face is present, do not show any people in the output, only ever show people who were in the original input image.",
        "easter_chick_cutout": "Show the persons in the photo with the exact same pose and background, but put them in a bright yellow Easter chick costume: a fluffy yellow onesie suit with a rounded hood, small orange beak on the hood above the forehead, and tiny chick wings as sleeves. Add soft plush texture and natural folds. Keep the person’s face, hairline (if visible), pose, and background exactly the same. If any of the body parts mentioned (for example hands and feet) are not present, do not add them to the photo. If no people are present, return the image unaltered. Do not change the overall compsition of the photo, do not add new people to the photo, only show each person in the photo one time.",
        "okay_wig": "Give the people in the photo bright orange, curly wigs. Preserve each person's face, expression, pose, framing and original background.",
        "toothless": "Give the people in the photo a playful toothless smile by removing only visible teeth. Preserve identity, facial proportions, pose, framing and background.",
        "buns": "Style each person's hair into two neat hair buns. Preserve identity, facial expression, hair color, pose, framing and background.",
        "cash_money": "Add floating banknotes and a playful money-themed atmosphere around the people. Preserve faces, identity, pose, framing and background.",
        "happy_birthday": "Add a birthday cake, colorful balloons and subtle confetti. Preserve the people, their identity, pose, framing and background.",
        "cutesy": "Add a cute pastel style with small hearts and sparkles. Preserve identity, facial expression, pose, framing and background.",
        "sticker_face": "Place small colorful playful sticker decals on the cheeks and forehead. Preserve identity, expression, natural skin texture, pose, framing and background.",
        "love_bug": "Add cute heart-shaped face stickers and delicate heart accents around the people. Preserve identity, facial features, pose, framing and background.",
        "wedding": "Dress the people in elegant wedding attire with realistic fabric and lighting. Preserve their faces, identity, pose, framing and background.",
        "sweet_hearts": "Add small pastel heart decorations and subtle romantic sparkles around the people. Preserve identity, pose, framing and background.",
        "bearded": "Give each person a festive long ginger beard while preserving their identity, facial expression, pose, framing and background.",
        "frosty": "Dress the people in a playful snowman-inspired winter costume with a scarf and top hat, keeping their faces visible. Preserve identity, pose, framing and background.",
        "easter_bunney_cutout": "Dress the people in fluffy Easter bunny costumes with long bunny ears, keeping their faces visible. Preserve identity, facial expression, pose, framing and background.",
        "locket": "Give the people a whimsical witch-inspired look with dark velvet clothing and subtle magical sparkles. Preserve faces, identity, pose, framing and background.",
        // <nawstore-extra-prompts>
        "nws_film_vintage": "Give the photo a faded vintage 35mm film look with warm highlights, lifted blacks, soft grain and a light leak.",
        "nws_bw_noir": "Turn the photo into a high-contrast cinematic black and white image with deep shadows and film grain.",
        "nws_pencil_sketch": "Redraw the photo as a detailed graphite pencil sketch on warm paper.",
        "nws_neon_glow": "Outline the people and objects in glowing pink-to-cyan neon lines over a darkened photo.",
        "nws_snow_fall": "Add gently falling snowflakes and a cool winter color grade to the photo.",
        "nws_ao_dai": "Dress the person in an elegant traditional Vietnamese ao dai: a long silk tunic with a high collar and side slits over loose trousers, in a rich color with subtle embroidered patterns. Keep the person's face, identity, expression, pose, framing and background unchanged. Do not add new people. If no person is present, return the image unaltered.",
        "nws_non_la": "Put a traditional Vietnamese conical palm-leaf hat (non la) on the person's head, worn naturally with a thin chin strap and realistic woven texture and shadows. Keep the person's face, identity, expression, pose, framing and background unchanged. Do not add new people. If no person is present, return the image unaltered.",
        "nws_tet_lixi": "Make it a Vietnamese Lunar New Year photo: the person holds a red lucky-money envelope with gold patterns, with yellow apricot blossom branches and a few red lanterns around the edges of the frame. Keep the person's face, identity, expression, pose, framing and background unchanged. Do not add new people. If no person is present, return the image unaltered.",
        "nws_christmas_sweater": "Dress the person in a cozy knitted Christmas sweater with a red, green and white reindeer and snowflake pattern. Keep the person's face, identity, expression, pose, framing and background unchanged. Do not add new people. If no person is present, return the image unaltered.",
        "nws_cat_buddy": "Add one small fluffy orange kitten sitting on the person's shoulder, looking at the camera, with realistic fur, lighting and shadows that match the photo. Keep the person's face, identity, expression, pose, framing and background unchanged. Do not add new people. If no person is present, return the image unaltered.",
        "nws_anime_style": "Redraw the photo in a polished Japanese anime illustration style with clean line art, cel shading and vivid colors, keeping the same people, pose, clothing, composition and background.",
        "nws_cam_disposable": "Disposable film camera look with flash, grain and date stamp.",
        "nws_cam_ccd": "Early 2000s CCD compact camera look.",
        "nws_cam_digicam": "Y2K digital camera look with flash and date stamp.",
        "nws_cam_retro70": "Faded warm 1970s print.",
        "nws_cam_polaroid": "Soft instant film colours.",
        "nws_cam_film_warm": "Warm golden film stock.",
        "nws_cam_film_green": "Cool film stock with green shadows.",
        "nws_cam_cinematic": "Teal and orange movie grade with letterbox bars.",
        "nws_cam_sepia": "Old sepia photograph.",
        "nws_cam_vhs": "VHS tape look with colour bleed and scanlines.",
        "nws_cam_lomo": "Saturated lomography with heavy vignette.",
        "nws_cam_cross": "Cross-processed slide film colours.",
        "nws_cam_pastel": "Soft pastel airy look.",
        "nws_cam_matte": "Matte faded look.",
        "nws_cam_bright": "Bright clean high-key look.",
        "nws_cam_moody": "Dark moody desaturated look.",
        "nws_cam_infrared": "Pink infrared foliage.",
        "nws_cam_nightflash": "Night party flash photo.",
        "nws_st_portrait": "Turn the photo into a professional studio portrait with soft key light, a clean seamless grey backdrop and gentle background blur. Keep the same people with the same faces, identities, expressions and poses, photorealistic, natural lighting that matches the photo. Do not add new people.",
        "nws_st_clay": "Recreate the photo as a handmade claymation figure scene: the people become cute clay figures with visible fingerprint texture and soft studio lighting. Keep the same people, faces, poses, clothing and composition, only change the rendering style.",
        "nws_st_oil": "Repaint the photo as a classical oil painting on canvas with rich visible brush strokes and warm gallery lighting. Keep the same people, faces, poses, clothing and composition, only change the rendering style.",
        "nws_st_3d_toon": "Recreate the photo as a high quality 3D animated movie still with soft global illumination, big expressive eyes and smooth stylised skin. Keep the same people, faces, poses, clothing and composition, only change the rendering style.",
        "nws_st_chibi": "Redraw the people as adorable chibi characters with big heads and small bodies in a clean pastel illustration, same outfits and colors. Keep the same people, faces, poses, clothing and composition, only change the rendering style.",
        "nws_st_popart": "Turn the photo into bold 1960s pop art with halftone dots, thick black outlines and flat bright primary colors. Keep the same people, faces, poses, clothing and composition, only change the rendering style.",
        "nws_st_ukiyoe": "Repaint the photo as a traditional Japanese ukiyo-e woodblock print with flat colors, fine outlines and textured paper. Keep the same people, faces, poses, clothing and composition, only change the rendering style.",
        "nws_st_figurine": "Turn each person into a detailed collectible figurine standing on a round clear base, glossy painted plastic, photographed on a desk. Keep the same people, faces, poses, clothing and composition, only change the rendering style.",
        "nws_st_plush": "Recreate the people as soft knitted wool dolls with yarn texture and button details, cozy lighting. Keep the same people, faces, poses, clothing and composition, only change the rendering style.",
        "nws_st_papercut": "Recreate the photo as layered paper-cut art with stacked colored paper layers and soft drop shadows. Keep the same people, faces, poses, clothing and composition, only change the rendering style.",
        "nws_st_sticker": "Turn the people into a cute die-cut sticker illustration with a thick white border, clean flat colors, on a plain light background. Keep the same people, faces, poses, clothing and composition, only change the rendering style.",
        "nws_st_korean_profile": "Make it a Korean photo studio profile shot: bright soft even lighting, clean pastel backdrop, flawless natural retouching while keeping real skin texture. Keep the same people with the same faces, identities, expressions and poses, photorealistic, natural lighting that matches the photo. Do not add new people.",
        "nws_st_yearbook": "Make it a 1990s school yearbook portrait with a mottled blue studio backdrop, soft flash and slight film grain. Keep the same people with the same faces, identities, expressions and poses, photorealistic, natural lighting that matches the photo. Do not add new people.",
        "nws_st_bw_studio": "Make it a dramatic black and white fine-art studio portrait with deep shadows and a single soft light. Keep the same people with the same faces, identities, expressions and poses, photorealistic, natural lighting that matches the photo. Do not add new people.",
        "nws_st_renaissance": "Repaint the photo as a Renaissance oil portrait with soft sfumato shading, dark background and period-style clothing. Keep the same faces and poses.",
        "nws_st_ink": "Repaint the photo as an East Asian ink wash painting with flowing black ink, soft grey washes and rice paper texture. Keep the same people, faces, poses, clothing and composition, only change the rendering style.",
        "nws_pet_puppy": "Add one fluffy puppy next to the person, close to them as if posing together for the photo, with realistic fur or feathers, lighting and shadows that match the photo. Keep the person's face, identity, expression, pose, framing and background unchanged. Do not add new people.",
        "nws_pet_kitten_arms": "Place one small fluffy kitten in the person's arms, held gently against the chest, with realistic fur and lighting. Keep the person's face, identity, expression, pose, framing and background unchanged. Do not add new people.",
        "nws_pet_bunny": "Add one fluffy white bunny next to the person, close to them as if posing together for the photo, with realistic fur or feathers, lighting and shadows that match the photo. Keep the person's face, identity, expression, pose, framing and background unchanged. Do not add new people.",
        "nws_pet_hamster": "Add one tiny cute hamster sitting on the person's shoulder. Keep the person's face, identity, expression, pose, framing and background unchanged. Do not add new people.",
        "nws_pet_teddy": "Add one big soft brown teddy bear next to the person, close to them as if posing together for the photo, with realistic fur or feathers, lighting and shadows that match the photo. Keep the person's face, identity, expression, pose, framing and background unchanged. Do not add new people.",
        "nws_pet_corgi": "Add one happy corgi dog next to the person, close to them as if posing together for the photo, with realistic fur or feathers, lighting and shadows that match the photo. Keep the person's face, identity, expression, pose, framing and background unchanged. Do not add new people.",
        "nws_pet_shiba": "Add one smiling shiba inu dog next to the person, close to them as if posing together for the photo, with realistic fur or feathers, lighting and shadows that match the photo. Keep the person's face, identity, expression, pose, framing and background unchanged. Do not add new people.",
        "nws_pet_golden": "Add one friendly golden retriever dog next to the person, close to them as if posing together for the photo, with realistic fur or feathers, lighting and shadows that match the photo. Keep the person's face, identity, expression, pose, framing and background unchanged. Do not add new people.",
        "nws_pet_parrot": "Add one colorful parrot perched on the person's shoulder. Keep the person's face, identity, expression, pose, framing and background unchanged. Do not add new people.",
        "nws_pet_duckling": "Add two tiny yellow ducklings next to the person, close to them as if posing together for the photo, with realistic fur or feathers, lighting and shadows that match the photo. Keep the person's face, identity, expression, pose, framing and background unchanged. Do not add new people.",
        "nws_pet_panda": "Add one baby panda next to the person, close to them as if posing together for the photo, with realistic fur or feathers, lighting and shadows that match the photo. Keep the person's face, identity, expression, pose, framing and background unchanged. Do not add new people.",
        "nws_pet_hedgehog": "Place one tiny hedgehog in the person's open hand. Keep the person's face, identity, expression, pose, framing and background unchanged. Do not add new people.",
        "nws_pet_fox": "Add one fluffy red fox cub next to the person, close to them as if posing together for the photo, with realistic fur or feathers, lighting and shadows that match the photo. Keep the person's face, identity, expression, pose, framing and background unchanged. Do not add new people.",
        "nws_pet_penguin": "Add one small baby penguin next to the person, close to them as if posing together for the photo, with realistic fur or feathers, lighting and shadows that match the photo. Keep the person's face, identity, expression, pose, framing and background unchanged. Do not add new people.",
        "nws_sc_supercar": "Place the person sitting in the driver's seat of a sleek red sports car with no logos, on a coastal road at golden hour, as a real photo. Keep the same people with the same faces, identities, expressions and poses, photorealistic, natural lighting that matches the photo. Do not add new people.",
        "nws_sc_jet": "Replace the background with the cream leather cabin of a luxury private jet with oval windows showing clouds. Keep the same people with the same faces, identities, expressions and poses, photorealistic, natural lighting that matches the photo. Do not add new people.",
        "nws_sc_paris": "Replace the background with a Paris street with the Eiffel Tower behind at sunset. Place the person naturally in the new scene with matching light, perspective and shadows, as a real travel photo. Keep the same people with the same faces, identities, expressions and poses, photorealistic, natural lighting that matches the photo. Do not add new people.",
        "nws_sc_tokyo": "Replace the background with a neon-lit Tokyo street at night after rain. Place the person naturally in the new scene with matching light, perspective and shadows, as a real travel photo. Keep the same people with the same faces, identities, expressions and poses, photorealistic, natural lighting that matches the photo. Do not add new people.",
        "nws_sc_seoul": "Replace the background with a traditional palace courtyard in Seoul in autumn. Place the person naturally in the new scene with matching light, perspective and shadows, as a real travel photo. Keep the same people with the same faces, identities, expressions and poses, photorealistic, natural lighting that matches the photo. Do not add new people.",
        "nws_sc_beach": "Replace the background with a tropical white sand beach with turquoise water and palm trees. Place the person naturally in the new scene with matching light, perspective and shadows, as a real travel photo. Keep the same people with the same faces, identities, expressions and poses, photorealistic, natural lighting that matches the photo. Do not add new people.",
        "nws_sc_snow_mountain": "Replace the background with snowy alpine mountains under a clear blue sky. Place the person naturally in the new scene with matching light, perspective and shadows, as a real travel photo. Keep the same people with the same faces, identities, expressions and poses, photorealistic, natural lighting that matches the photo. Do not add new people.",
        "nws_sc_sunset": "Replace the background with a glowing orange and purple sunset over the sea. Place the person naturally in the new scene with matching light, perspective and shadows, as a real travel photo. Keep the same people with the same faces, identities, expressions and poses, photorealistic, natural lighting that matches the photo. Do not add new people.",
        "nws_sc_halong": "Replace the background with Ha Long Bay in Vietnam with limestone islands and emerald water. Place the person naturally in the new scene with matching light, perspective and shadows, as a real travel photo. Keep the same people with the same faces, identities, expressions and poses, photorealistic, natural lighting that matches the photo. Do not add new people.",
        "nws_sc_hoian": "Replace the background with Hoi An ancient town in Vietnam at night with colorful silk lanterns. Place the person naturally in the new scene with matching light, perspective and shadows, as a real travel photo. Keep the same people with the same faces, identities, expressions and poses, photorealistic, natural lighting that matches the photo. Do not add new people.",
        "nws_sc_dalat": "Replace the background with a misty pine forest in Da Lat, Vietnam in the morning. Place the person naturally in the new scene with matching light, perspective and shadows, as a real travel photo. Keep the same people with the same faces, identities, expressions and poses, photorealistic, natural lighting that matches the photo. Do not add new people.",
        "nws_sc_newyork": "Replace the background with a busy New York City avenue with yellow taxis and skyscrapers. Place the person naturally in the new scene with matching light, perspective and shadows, as a real travel photo. Keep the same people with the same faces, identities, expressions and poses, photorealistic, natural lighting that matches the photo. Do not add new people.",
        "nws_sc_santorini": "Replace the background with white houses with blue domes in Santorini above the Aegean sea. Place the person naturally in the new scene with matching light, perspective and shadows, as a real travel photo. Keep the same people with the same faces, identities, expressions and poses, photorealistic, natural lighting that matches the photo. Do not add new people.",
        "nws_sc_sakura": "Replace the background with a Kyoto temple path under blooming cherry blossoms. Place the person naturally in the new scene with matching light, perspective and shadows, as a real travel photo. Keep the same people with the same faces, identities, expressions and poses, photorealistic, natural lighting that matches the photo. Do not add new people.",
        "nws_sc_aurora": "Replace the background with a snowy night landscape under green northern lights. Place the person naturally in the new scene with matching light, perspective and shadows, as a real travel photo. Keep the same people with the same faces, identities, expressions and poses, photorealistic, natural lighting that matches the photo. Do not add new people.",
        "nws_sc_desert": "Replace the background with golden sand dunes in a desert at sunset. Place the person naturally in the new scene with matching light, perspective and shadows, as a real travel photo. Keep the same people with the same faces, identities, expressions and poses, photorealistic, natural lighting that matches the photo. Do not add new people.",
        "nws_sc_swiss": "Replace the background with a green Swiss alpine valley with a red train and snowy peaks. Place the person naturally in the new scene with matching light, perspective and shadows, as a real travel photo. Keep the same people with the same faces, identities, expressions and poses, photorealistic, natural lighting that matches the photo. Do not add new people.",
        "nws_sc_venice": "Replace the background with a Venice canal with gondolas and old colorful buildings. Place the person naturally in the new scene with matching light, perspective and shadows, as a real travel photo. Keep the same people with the same faces, identities, expressions and poses, photorealistic, natural lighting that matches the photo. Do not add new people.",
        "nws_sc_yacht": "Replace the background with the deck of a white luxury yacht on deep blue sea. Place the person naturally in the new scene with matching light, perspective and shadows, as a real travel photo. Keep the same people with the same faces, identities, expressions and poses, photorealistic, natural lighting that matches the photo. Do not add new people.",
        "nws_sc_sunflower": "Replace the background with a wide sunflower field under a blue summer sky. Place the person naturally in the new scene with matching light, perspective and shadows, as a real travel photo. Keep the same people with the same faces, identities, expressions and poses, photorealistic, natural lighting that matches the photo. Do not add new people.",
        "nws_sc_lavender": "Replace the background with rows of purple lavender fields in Provence at golden hour. Place the person naturally in the new scene with matching light, perspective and shadows, as a real travel photo. Keep the same people with the same faces, identities, expressions and poses, photorealistic, natural lighting that matches the photo. Do not add new people.",
        "nws_sc_saigon": "Replace the background with the Saigon skyline at night by the river with city lights. Place the person naturally in the new scene with matching light, perspective and shadows, as a real travel photo. Keep the same people with the same faces, identities, expressions and poses, photorealistic, natural lighting that matches the photo. Do not add new people.",
        "nws_art_flowers": "Surround the person with blooming colorful flowers growing around the edges of the frame. Keep the person's face, identity, expression, pose, framing and background unchanged. Do not add new people.",
        "nws_art_pastel_dream": "Turn the photo into a dreamy pastel fantasy with soft clouds, sparkles and a pink-lilac glow. Keep the same people, faces, poses, clothing and composition, only change the rendering style.",
        "nws_art_comic": "Redraw the photo as a colorful comic book panel with bold ink lines, halftone shading and dramatic action lines. Keep the same people, faces, poses, clothing and composition, only change the rendering style.",
        "nws_art_fantasy": "Add swirling glowing magic particles and soft light trails around the person, enchanted fantasy atmosphere. Keep the person's face, identity, expression, pose, framing and background unchanged. Do not add new people.",
        "nws_art_galaxy": "Replace the background with a vivid galaxy full of stars and nebula colors. Keep the same people with the same faces, identities, expressions and poses, photorealistic, natural lighting that matches the photo. Do not add new people.",
        "nws_art_butterfly": "Add many delicate colorful butterflies flying around the person. Keep the person's face, identity, expression, pose, framing and background unchanged. Do not add new people.",
        "nws_art_cherry_rain": "Add pink cherry blossom petals falling gently through the air around the person. Keep the person's face, identity, expression, pose, framing and background unchanged. Do not add new people.",
        "nws_art_stained": "Recreate the photo as a stained glass window with bright colored glass pieces and dark lead lines. Keep the same people, faces, poses, clothing and composition, only change the rendering style.",
        "nws_art_mosaic": "Recreate the photo as an ancient tile mosaic made of small colored stone tiles. Keep the same people, faces, poses, clothing and composition, only change the rendering style.",
        "nws_art_starry": "Repaint the photo in the style of Van Gogh's Starry Night with swirling thick brush strokes in blue and yellow. Keep the same people, faces, poses, clothing and composition, only change the rendering style.",
        "nws_art_bokeh": "Replace the background with soft colorful bokeh city lights at night, shallow depth of field. Keep the same people with the same faces, identities, expressions and poses, photorealistic, natural lighting that matches the photo. Do not add new people.",
        "nws_art_rainbow": "Add a soft bright rainbow arching across the sky behind the person and a light colorful glow. Keep the person's face, identity, expression, pose, framing and background unchanged. Do not add new people.",
        "nws_art_gold_glitter": "Add sparkling gold glitter and confetti floating in the air around the person, festive glow. Keep the person's face, identity, expression, pose, framing and background unchanged. Do not add new people.",
        "nws_art_double": "Make an artistic double exposure: blend a misty forest landscape inside the person's silhouette on a clean light background, keep the face clearly visible.",
        "nws_look_glasses": "Put a pair of stylish black rectangular prescription glasses on the person's face, fitted naturally on the nose and ears. Keep the person's face, identity, expression, pose, framing and background unchanged. Do not add new people.",
        "nws_look_sunglasses": "Put a pair of fashionable dark sunglasses on the person's face, fitted naturally. Keep the person's face, identity, expression, pose, framing and background unchanged. Do not add new people.",
        "nws_look_wavy_hair": "Change the person's hairstyle to long soft wavy hair of the same natural color. Keep the person's face, identity, expression, pose, framing and background unchanged. Do not add new people.",
        "nws_look_pink_hair": "Dye the person's hair a soft pastel pink, keeping the same hairstyle and length. Keep the person's face, identity, expression, pose, framing and background unchanged. Do not add new people.",
        "nws_look_hanbok": "Dress the person in an elegant traditional Korean hanbok with a bright jacket and full skirt. Keep the person's face, identity, expression, pose, framing and background unchanged. Do not add new people.",
        "nws_look_suit": "Dress the person in a well-tailored dark suit with a crisp white shirt. Keep the person's face, identity, expression, pose, framing and background unchanged. Do not add new people.",
        "nws_look_pearls": "Add elegant pearl drop earrings and a delicate pearl necklace to the person. Keep the person's face, identity, expression, pose, framing and background unchanged. Do not add new people.",
        "nws_look_beret": "Put a classic French wool beret on the person's head, worn slightly tilted. Keep the person's face, identity, expression, pose, framing and background unchanged. Do not add new people.",
        "nws_look_hoodie": "Dress the person in an oversized streetwear hoodie with no logos or text. Keep the person's face, identity, expression, pose, framing and background unchanged. Do not add new people.",
        "nws_look_flower_crown": "Put a fresh flower crown of small pink and white blossoms on the person's head. Keep the person's face, identity, expression, pose, framing and background unchanged. Do not add new people.",
        "nws_boi_dode": "Fortune card: is today a red (lucky) or black (unlucky) day.",
        "nws_boi_nenky": "Fortune card: one thing to do and one thing to avoid today.",
        "nws_boi_tinhduyen": "Fortune card: today's love luck percentage.",
        "nws_boi_vutru": "Fortune card: a message from the universe for today.",
        "nws_boi_que": "Fortune card: today's fortune stick reading, lucky number and colour.",
        "nws_boi_tarot": "Fortune card: draw one tarot card and read its meaning.",
        "nws_boi_cung": "Fortune card: today's lucky zodiac sign and lucky colour.",
        "nws_boi_tienbac": "Fortune card: today's money luck percentage.",
        "nws_boi_kieptruoc": "Fortune card: a funny guess of who you were in a past life.",
        "nws_boi_tuonglai": "Fortune card: a cheerful guess of your life in ten years.",
        "nws_boi_nguoiyeu": "Fortune card: initial, height, job and personality of a future partner.",
        "nws_boi_thicu": "Fortune card: a playful guess of the next exam score.",
        "nws_boi_angi": "Fortune card: the universe picks what to eat today.",
        "nws_boi_convat": "Fortune card: which animal matches your mood today.",
        "nws_boi_crush": "Fortune card: what your crush thinks of you and a match percentage.",
        "nws_boi_cokhong": "Fortune card: a magic yes or no answer to the question on your mind.",
        "nws_boi_nangluong": "Fortune card: today's energy battery level and a tip.",
        "nws_giai_bai": "Homework helper: read the exercise in the photo and show the answers.",
    // </nawstore-extra-prompts>
    };
    // Generated by tools/sync_catalog.py: djb2 hash of each catalog prompt -> effect key,
    // so the backend gets effectId (free local filter) when Locket sends prompt text.
    var promptHashes = {
        // <nawstore-prompt-hashes>
        "02333c8d": "easter_chick_cutout",
        "0271e79c": "wedding",
        "03de165f": "okay_wig",
        "0486853a": "nws_boi_tienbac",
        "048f6b3d": "nws_sc_saigon",
        "05868b7e": "cute_zombie",
        "06181f05": "nws_boi_kieptruoc",
        "09a7bbaf": "nws_cam_film_warm",
        "0b0c102f": "looks_maxxing",
        "0bdce6c7": "locket",
        "0c067302": "nws_cam_vhs",
        "0c073e1b": "bowling_ball",
        "0e34a50c": "mohawk",
        "0e3b11c7": "nws_look_flower_crown",
        "0efab01a": "nws_boi_nguoiyeu",
        "0f256f83": "beard",
        "0f3b9ae8": "clown",
        "0fb785b9": "okay_wig",
        "15992968": "nws_sc_tokyo",
        "15a54a91": "nws_pencil_sketch",
        "161be1fa": "nws_sc_paris",
        "183b0848": "nws_st_ink",
        "18eed2fd": "golden_hour",
        "1bfe0c63": "slimed",
        "1cdbb24c": "princess",
        "1d1a4354": "nws_cat_buddy",
        "1d3e0dd3": "nws_sc_halong",
        "1d4355fc": "nws_christmas_sweater",
        "1d924d6b": "tatted",
        "1e6710c8": "nws_sc_sakura",
        "1e674384": "nws_st_ukiyoe",
        "1ebc5ac2": "nws_pet_fox",
        "22cf313c": "easter_bunney_cutout",
        "239a11bd": "spooky_ghost",
        "26a270c7": "nws_anime_style",
        "270ab4aa": "frosty",
        "2720a1a0": "watercolor_art",
        "279703c6": "nws_pet_kitten_arms",
        "28289848": "nws_cam_moody",
        "29791f5c": "nws_pet_golden",
        "29d171b6": "nws_st_portrait",
        "29f910bf": "nws_art_starry",
        "2aee33cc": "nws_look_suit",
        "2b036de1": "nws_art_mosaic",
        "2de5051d": "happy_birthday",
        "30a94254": "nws_boi_dode",
        "31266d8f": "nws_sc_venice",
        "32899388": "nws_tet_lixi",
        "3296152d": "nws_st_bw_studio",
        "35b3620b": "cash_money",
        "37410472": "nws_sc_beach",
        "37e758fe": "nws_pet_puppy",
        "38c4a4d7": "disco_lights",
        "39b084a1": "nws_cam_bright",
        "3c971fdb": "nws_st_plush",
        "3d5526ea": "cowboy_cowgirl",
        "41e604f9": "nws_art_pastel_dream",
        "423d88b6": "flower_crown",
        "42622974": "toothless",
        "43213d9e": "nws_boi_vutru",
        "43a8df27": "nws_sc_newyork",
        "447ff42c": "tatted",
        "44cc8a68": "nws_boi_tinhduyen",
        "49d96a9f": "nws_cam_polaroid",
        "4a3c52e2": "cutesy",
        "4c4882fe": "volcano_lava",
        "4ce02588": "nws_boi_angi",
        "4d163957": "nws_cam_matte",
        "4ea802f3": "nws_st_renaissance",
        "508d11db": "influencer",
        "50c2731e": "nws_art_gold_glitter",
        "519e768d": "nws_pet_bunny",
        "5225ab3a": "nws_sc_supercar",
        "52f38e31": "jungle_leaf",
        "53272eaa": "braces",
        "5396d1b0": "nws_pet_duckling",
        "545e44e0": "blonde_bleached",
        "560d29ea": "superhero_cape",
        "56c044fb": "bye_brows",
        "581a31e8": "looks_maxxing",
        "59ae72bd": "nws_sc_desert",
        "5c0f0dbc": "nws_art_comic",
        "5d6e562f": "nws_pet_parrot",
        "5de5ebd5": "clown",
        "5f8c41c6": "sticker_face",
        "62543c6d": "bearded",
        "625a02dc": "easter_chick_cutout",
        "63b77b81": "nws_look_glasses",
        "646bda2e": "mohawk",
        "6565e8dc": "flower_crown",
        "666abc1e": "leprechaun",
        "66efed88": "nws_giai_bai",
        "6835f408": "nws_art_fantasy",
        "6847971f": "santa_cutout",
        "6aa2aea1": "nws_cam_lomo",
        "6e0a1cd7": "buns",
        "6e3f69ac": "bearded",
        "72ee48f4": "nws_cam_ccd",
        "73102301": "nws_pet_penguin",
        "732083fe": "nws_pet_teddy",
        "734ba042": "giant_spider",
        "75405e86": "nws_boi_tuonglai",
        "764b13ec": "leprechaun",
        "77182938": "nws_sc_seoul",
        "774f743c": "nws_boi_tarot",
        "785f43d1": "bye_brows",
        "7868dbc4": "nws_look_beret",
        "792fcd85": "princess",
        "79f622b3": "sweet_hearts",
        "7a39c0f7": "lucky_face",
        "7b394c6e": "cowboy_cowgirl",
        "7b9063f4": "nws_pet_shiba",
        "7c94ccfd": "buns",
        "7d5f70ab": "nws_boi_thicu",
        "7dfc4280": "harry_potter",
        "839489b8": "nws_sc_hoian",
        "844d8054": "nws_boi_crush",
        "858ddb4e": "nws_sc_jet",
        "859aab23": "bob_cut",
        "86d9f8f1": "nws_look_hoodie",
        "879b6c2f": "shrek_ogre",
        "89ce9ac4": "fireworks",
        "89e70032": "nws_cam_cross",
        "8d1e66ed": "nws_st_oil",
        "8f552cc7": "nws_boi_cung",
        "94e597df": "elf_cutout",
        "99d061c8": "nws_art_butterfly",
        "9f471dfb": "nws_boi_cokhong",
        "9f95a810": "influencer",
        "9fcc0d3f": "nws_st_yearbook",
        "a06d4e15": "nws_cam_nightflash",
        "a1b8b78a": "toothless",
        "a21ba78e": "nws_sc_dalat",
        "a2939e18": "love_bug",
        "a4bb4e01": "love_bug",
        "a62e814a": "sweet_hearts",
        "a6bde9c3": "rain_storm",
        "a787cca8": "sticker_face",
        "a7bf0408": "beard",
        "aa468be0": "nws_sc_sunset",
        "ac9baa06": "nws_look_pink_hair",
        "ae86d6b5": "nws_art_double",
        "ae971c36": "fire_flame",
        "aedce952": "fortnite_llama",
        "b2491aaf": "nws_look_wavy_hair",
        "b49da87d": "nws_bw_noir",
        "b4ef3832": "nws_cam_film_green",
        "b822b100": "nws_st_figurine",
        "b94ffa5d": "blonde_bleached",
        "ba2b009e": "locket",
        "bd73b7a8": "nws_cam_cinematic",
        "bef51827": "wedding",
        "c0ffee84": "nws_boi_que",
        "c13c5bee": "nws_st_3d_toon",
        "c36f577b": "ufo_alien",
        "c38aceef": "nws_cam_retro70",
        "c3abb011": "cash_money",
        "c4fbdbb5": "nws_st_papercut",
        "c56de1c7": "nws_art_stained",
        "c5851105": "nws_look_hanbok",
        "c88a1925": "nws_st_chibi",
        "cb472d10": "santa_cutout",
        "cc764e82": "nws_cam_pastel",
        "d04909b5": "nws_art_cherry_rain",
        "d1885765": "nws_cam_digicam",
        "d2405abb": "lucky_face",
        "d306bc3f": "nws_film_vintage",
        "d34550e7": "elf_cutout",
        "d3d8efc2": "nws_st_korean_profile",
        "d407e34f": "nws_ao_dai",
        "d4d61c2e": "giraffe",
        "d520fd3c": "nws_cam_disposable",
        "d77164b3": "nws_boi_convat",
        "d8bb7aa9": "bob_cut",
        "d8c3f284": "nws_pet_corgi",
        "da2826c6": "nws_sc_yacht",
        "da78a02a": "minecraft",
        "da8a2f5a": "nws_art_rainbow",
        "db0dfe97": "rose_flower",
        "dc521da7": "nws_cam_infrared",
        "dcc94626": "nws_art_bokeh",
        "dd7bcd04": "easter_bunney_cutout",
        "dfeaa6d7": "nws_look_pearls",
        "e0208191": "bowling_ball",
        "e086dd36": "nws_non_la",
        "e12e4c0e": "nws_sc_lavender",
        "e1316fc3": "nws_boi_nangluong",
        "e55019c4": "ocean_underwater",
        "e604d1b3": "nws_snow_fall",
        "e648bdba": "new_year_2026",
        "e8e99f8a": "happy_birthday",
        "eb9bc579": "pirate_hat",
        "ecf4ecf3": "nws_sc_sunflower",
        "ef083652": "nws_pet_hedgehog",
        "ef594a36": "nws_pet_panda",
        "f18058bd": "nws_look_sunglasses",
        "f3142c82": "nws_boi_nenky",
        "f4be5f35": "braces",
        "f52a2041": "nws_pet_hamster",
        "f52c4edb": "nws_art_flowers",
        "f6001413": "nws_sc_santorini",
        "f75446e2": "cutesy",
        "f7a59000": "nws_cam_sepia",
        "f8cf8ac5": "nws_sc_snow_mountain",
        "f94ec879": "nws_sc_aurora",
        "f9a192b9": "giraffe",
        "fc173cee": "nws_art_galaxy",
        "fc829697": "nws_st_sticker",
        "fc851f9e": "slimed",
        "fd12d98e": "nws_neon_glow",
        "fd6727f3": "nws_st_popart",
        "fd7f4bb7": "nws_sc_swiss",
        "fe1af50c": "frosty",
        "fed43cfd": "nws_st_clay"
    // </nawstore-prompt-hashes>
    };
    var promptAliases = {
        "stk_rose_flower": "rose_flower",
        "stk_shrek_ogre": "shrek_ogre",
        "stk_superhero_cape": "superhero_cape",
        "stk_spooky_ghost": "spooky_ghost",
        "stk_pirate_hat": "pirate_hat",
        "stk_volcano_lava": "volcano_lava",
        "stk_rain_storm": "rain_storm",
        "stk_fortnite_llama": "fortnite_llama",
        "stk_watercolor_art": "watercolor_art",
        "stk_golden_hour": "golden_hour",
        "stk_jungle_leaf": "jungle_leaf",
        "stk_cute_zombie": "cute_zombie",
        "stk_fireworks": "fireworks",
        "stk_new_year_2026": "new_year_2026",
        "stk_harry_potter": "harry_potter",
        "stk_minecraft": "minecraft",
        "stk_fire_flame": "fire_flame",
        "stk_giant_spider": "giant_spider",
        "stk_ocean_underwater": "ocean_underwater",
        "stk_ufo_alien": "ufo_alien",
        "stk_dio_disco": "disco_lights",
        "disco": "disco_lights",
        "stk_dio_pm2": "locket",
        "stk_dio_cash": "cash_money",
        "cash": "cash_money",
        "stk_dio_wedding": "wedding",
        "stk_dio_cowboy": "cowboy_cowgirl",
        "cowboy": "cowboy_cowgirl",
        "stk_dio_looksmaxing": "looks_maxxing",
        "looksmaxing": "looks_maxxing",
        "stk_dio_orange_wig": "okay_wig",
        "orange_wig": "okay_wig",
        "stk_dio_bleached_hair": "blonde_bleached",
        "bleached_hair": "blonde_bleached",
        "stk_dio_bob": "bob_cut",
        "bob": "bob_cut",
        "stk_dio_bearded": "beard",
        "stk_dio_bearded_holiday": "bearded",
        "stk_dio_sweat_hearts": "sweet_hearts",
        "sweat_hearts": "sweet_hearts",
        "stk_dio_elf": "elf_cutout",
        "elf": "elf_cutout",
        "stk_dio_santa": "santa_cutout",
        "santa": "santa_cutout",
        "stk_dio_easter_bunny": "easter_bunney_cutout",
        "easter_bunny": "easter_bunney_cutout",
        "stk_dio_easter_chick": "easter_chick_cutout",
        "easter_chick": "easter_chick_cutout",
        "stk_dio_toothless": "toothless",
        "stk_dio_bye_brows": "bye_brows",
        "stk_dio_bowling_ball": "bowling_ball",
        "stk_dio_buns": "buns",
        "stk_dio_tatted": "tatted",
        "stk_dio_mohawk": "mohawk",
        "stk_dio_braces": "braces",
        "stk_dio_slimed": "slimed",
        "stk_dio_princess": "princess",
        "stk_dio_happy_birthday": "happy_birthday",
        "stk_dio_cutesy": "cutesy",
        "stk_dio_sticker_face": "sticker_face",
        "stk_dio_flower_crown": "flower_crown",
        "stk_dio_love_bug": "love_bug",
        "stk_dio_giraffe": "giraffe",
        "stk_dio_clown": "clown",
        "stk_dio_leprechaun": "leprechaun",
        "stk_dio_lucky_face": "lucky_face",
        "stk_dio_frosty": "frosty",
        "stk_dio_influencer": "influencer"
    };
    // Number of transparent photo slots in the self-hosted frame assets.
    // A single source may fill four slots; this does not create four separate shots.
    var compositions = {
        "frame_berry_days": 4,
        "frame_happy_snap": 4,
        "frame_sky_diary": 4,
        "photobooth_4cut": 4,
        "photobooth_cute": 4,
        "pb_holo_4cut": 4,
        "pb_scrapbook_ripped_4cut": 4,
        "pb_ripped_paper_4cut": 4,
        "pb_denim_ripped_2x2": 4,
        "frame_classic_pb": 1,
        "sticker_b_nh_lu_n_minh_tu": 1,
        "cmt_locket": 1,
        "khung_hello_kitty_pastel_ng_t_ng_o": 1,
        "khung_hello_kitty_h_ng_pastel": 1,
        "khung_nh_n_pastel_vi_n_ren": 1,
        "khung_nh_hoa_pastel_vi_n_xanh_m_nh": 1,
        "khung_nh_vu_ng_m_ng_nh_n_b_c": 1,
        "khung_kh_ng_gian_xanh_pastel": 1,
        "khung_vu_ng_ng_i_sao_h_ng_pastel": 1,
        "khung_nh_pastel_vi_n_s_h_i_c_u": 1,
        "khung_nh_shin_chan_vi_n_m_nh": 1,
        "khung_anh_o_kitty_v_sao": 1,
        "khung_xanh_v_tay_sao_v_ng": 1,
        "sinh_nh_t_hello_kitty_ho_i_c": 1,
        "pb_single_y2k_silver_holo": 1,
        "pb_single_denim_ripped": 1,
        "pb_single_film_nostalgia": 1,
        // <nawstore-compositions>
        "nws_pb_film_strip": 4,
        "nws_pb_tet": 4,
        "nws_pb_noel": 4,
        "nws_pb_bestie": 4,
        "nws_pb2_couple": 2,
        "nws_pb2_film": 2,
        "nws_pb2_sky": 2,
        "nws_frame_lace": 1,
        "nws_frame_y2k": 1,
        "nws_frame_floral": 1,
        "nws_pb_scrapbook": 4,
        "nws_pb_starrainbow": 4,
        "nws_pb_galaxy": 4,
        "nws_pb_birthday": 4,
        "nws_pb2_kitty": 2,
        "nws_pb_teddy": 4,
        "nws_frame_bunny": 1,
        "nws_pb2_puppy": 2,
        "nws_pb3_film": 3,
        "nws_pb3_cyber": 3,
        "nws_pb3_matcha": 3,
        "nws_pb3_coquette": 3,
        "nws_pb3_seoul": 3,
        "nws_pb3_gold": 3,
        "nws_frame_polaroid": 1,
        "nws_frame_tet": 1,
        "nws_frame_noel": 1,
        "nws_t_korea_1": 1,
        "nws_t_coquette_1": 1,
        "nws_t_matcha_1": 1,
        "nws_t_y2k_1": 1,
        "nws_t_pet_1": 1,
        "nws_t_love_1": 1,
        "nws_t_bestie_1": 1,
        "nws_t_birthday_1": 1,
        "nws_t_tet_1": 1,
        "nws_t_noel_1": 1,
        "nws_t_film_1": 1,
        "nws_t_fan_1": 1,
        "nws_t_concert_1": 1,
        "nws_t_beach_1": 1,
        "nws_t_sakura_1": 1,
        "nws_t_galaxy_1": 1,
        "nws_t_news_1": 1,
        "nws_t_strawberry_1": 1,
        "nws_t_cafe_1": 1,
        "nws_t_school_1": 1,
        "nws_t_halloween_1": 1,
        "nws_t_valentine_1": 1,
        "nws_t_travel_1": 1,
        "nws_t_ocean_1": 1,
        "nws_t_bear_1": 1,
        "nws_t_gold_1": 1,
        "nws_t_korea_2s": 2,
        "nws_t_coquette_2s": 2,
        "nws_t_matcha_2s": 2,
        "nws_t_y2k_2s": 2,
        "nws_t_pet_2s": 2,
        "nws_t_love_2s": 2,
        "nws_t_bestie_2s": 2,
        "nws_t_birthday_2s": 2,
        "nws_t_tet_2s": 2,
        "nws_t_noel_2s": 2,
        "nws_t_film_2s": 2,
        "nws_t_fan_2s": 2,
        "nws_t_concert_2s": 2,
        "nws_t_beach_2s": 2,
        "nws_t_sakura_2s": 2,
        "nws_t_galaxy_2s": 2,
        "nws_t_news_2s": 2,
        "nws_t_strawberry_2s": 2,
        "nws_t_cafe_2s": 2,
        "nws_t_school_2s": 2,
        "nws_t_halloween_2s": 2,
        "nws_t_valentine_2s": 2,
        "nws_t_travel_2s": 2,
        "nws_t_ocean_2s": 2,
        "nws_t_bear_2s": 2,
        "nws_t_gold_2s": 2,
        "nws_t_korea_2v": 2,
        "nws_t_coquette_2v": 2,
        "nws_t_matcha_2v": 2,
        "nws_t_y2k_2v": 2,
        "nws_t_pet_2v": 2,
        "nws_t_love_2v": 2,
        "nws_t_bestie_2v": 2,
        "nws_t_birthday_2v": 2,
        "nws_t_tet_2v": 2,
        "nws_t_noel_2v": 2,
        "nws_t_film_2v": 2,
        "nws_t_fan_2v": 2,
        "nws_t_concert_2v": 2,
        "nws_t_beach_2v": 2,
        "nws_t_sakura_2v": 2,
        "nws_t_galaxy_2v": 2,
        "nws_t_news_2v": 2,
        "nws_t_strawberry_2v": 2,
        "nws_t_cafe_2v": 2,
        "nws_t_school_2v": 2,
        "nws_t_halloween_2v": 2,
        "nws_t_valentine_2v": 2,
        "nws_t_travel_2v": 2,
        "nws_t_ocean_2v": 2,
        "nws_t_bear_2v": 2,
        "nws_t_gold_2v": 2,
        "nws_t_korea_2p": 2,
        "nws_t_coquette_2p": 2,
        "nws_t_y2k_2p": 2,
        "nws_t_love_2p": 2,
        "nws_t_fan_2p": 2,
        "nws_t_beach_2p": 2,
        "nws_t_travel_2p": 2,
        "nws_t_cafe_2p": 2,
        "nws_t_sakura_2p": 2,
        "nws_t_korea_3r": 3,
        "nws_t_coquette_3r": 3,
        "nws_t_matcha_3r": 3,
        "nws_t_y2k_3r": 3,
        "nws_t_pet_3r": 3,
        "nws_t_love_3r": 3,
        "nws_t_bestie_3r": 3,
        "nws_t_birthday_3r": 3,
        "nws_t_tet_3r": 3,
        "nws_t_noel_3r": 3,
        "nws_t_film_3r": 3,
        "nws_t_fan_3r": 3,
        "nws_t_concert_3r": 3,
        "nws_t_beach_3r": 3,
        "nws_t_sakura_3r": 3,
        "nws_t_galaxy_3r": 3,
        "nws_t_news_3r": 3,
        "nws_t_strawberry_3r": 3,
        "nws_t_cafe_3r": 3,
        "nws_t_school_3r": 3,
        "nws_t_halloween_3r": 3,
        "nws_t_valentine_3r": 3,
        "nws_t_travel_3r": 3,
        "nws_t_ocean_3r": 3,
        "nws_t_bear_3r": 3,
        "nws_t_gold_3r": 3,
        "nws_t_korea_3s": 3,
        "nws_t_coquette_3s": 3,
        "nws_t_matcha_3s": 3,
        "nws_t_y2k_3s": 3,
        "nws_t_pet_3s": 3,
        "nws_t_love_3s": 3,
        "nws_t_bestie_3s": 3,
        "nws_t_birthday_3s": 3,
        "nws_t_tet_3s": 3,
        "nws_t_noel_3s": 3,
        "nws_t_film_3s": 3,
        "nws_t_fan_3s": 3,
        "nws_t_concert_3s": 3,
        "nws_t_beach_3s": 3,
        "nws_t_sakura_3s": 3,
        "nws_t_galaxy_3s": 3,
        "nws_t_news_3s": 3,
        "nws_t_strawberry_3s": 3,
        "nws_t_cafe_3s": 3,
        "nws_t_school_3s": 3,
        "nws_t_halloween_3s": 3,
        "nws_t_valentine_3s": 3,
        "nws_t_travel_3s": 3,
        "nws_t_ocean_3s": 3,
        "nws_t_bear_3s": 3,
        "nws_t_gold_3s": 3,
        "nws_t_korea_4": 4,
        "nws_t_coquette_4": 4,
        "nws_t_matcha_4": 4,
        "nws_t_y2k_4": 4,
        "nws_t_pet_4": 4,
        "nws_t_love_4": 4,
        "nws_t_bestie_4": 4,
        "nws_t_birthday_4": 4,
        "nws_t_tet_4": 4,
        "nws_t_noel_4": 4,
        "nws_t_film_4": 4,
        "nws_t_fan_4": 4,
        "nws_t_concert_4": 4,
        "nws_t_beach_4": 4,
        "nws_t_sakura_4": 4,
        "nws_t_galaxy_4": 4,
        "nws_t_news_4": 4,
        "nws_t_strawberry_4": 4,
        "nws_t_cafe_4": 4,
        "nws_t_school_4": 4,
        "nws_t_halloween_4": 4,
        "nws_t_valentine_4": 4,
        "nws_t_travel_4": 4,
        "nws_t_ocean_4": 4,
        "nws_t_bear_4": 4,
        "nws_t_gold_4": 4,
        "cf_aesthetic_03_red_tv_3slots": 3,
        "cf_aesthetic_07_snoopy_navy_2slots": 2,
        "cf_aesthetic_08_spiderman_2slots": 2,
        "cf_cuios_widget_aura": 1,
        "cf_cuios_widget_gold": 1,
        "cf_cuios_widget_rose": 1,
        "cf_cute_03_hello_kitty": 1,
        "cf_cute_04_kuromi_purple": 1,
        "cf_cute_10_locket_yellow_4slots": 4,
        "cf_locket_01_pink_purple_4slots": 4,
        "cf_locket_02_y2k_neon_4slots": 4,
        "cf_meme_01_museum_frame": 1,
        "cf_meme_02_bodybuilder_face": 1,
        "cf_meme_06_drake_2slots": 2,
        "cf_meme_07_sieu_ba_khi_smoke": 1,
        "cf_meme_08_free_fire_4slots": 4,
        "cf_meme_09_sieu_ba_khi_flame": 1,
        "cf_than_tuong_blackpink": 4,
        "cf_than_tuong_bts": 4,
        "cf_than_tuong_hieuthuhai": 4,
        "cf_than_tuong_j97": 4,
        "cf_than_tuong_jennie": 4,
        "cf_than_tuong_jhope": 4,
        "cf_than_tuong_jimin": 4,
        "cf_than_tuong_jin": 4,
        "cf_than_tuong_jisoo": 4,
        "cf_than_tuong_jungkook": 4,
        "cf_than_tuong_lisa": 4,
        "cf_than_tuong_messi": 4,
        "cf_than_tuong_neymar": 4,
        "cf_than_tuong_rm": 4,
        "cf_than_tuong_ronaldo": 4,
        "cf_than_tuong_rose": 4,
        "cf_than_tuong_sonk": 2,
        "cf_than_tuong_sontung": 4,
        "cf_than_tuong_suga": 4,
        "cf_than_tuong_v": 4,
        "cf_tuoi_tho_cars_2": 2,
        "cf_tuoi_tho_chuoi_2": 2,
        "cf_tuoi_tho_conan_2": 2,
        "cf_tuoi_tho_doraemon_1": 1,
        "cf_tuoi_tho_elsa_4": 4,
        "cf_tuoi_tho_oggy_3": 3,
        "cf_tuoi_tho_one_piece_2": 2,
        "cf_tuoi_tho_pokemon_2": 2,
        "cf_tuoi_tho_pororo_3": 3,
        "cf_tuoi_tho_shin_2_may": 2,
        "cf_tuoi_tho_spongebob_2": 2,
        "cf_tuoi_tho_tom_jerry_1": 1,
        "nws_c_vip_ngoaile": 1,
        "nws_c_vip_duo": 2,
        "nws_c_vip_trio": 3,
        "nws_c_vip_quad": 4,
        "nws_c_vip_pearl": 1,
        "nws_c_vip_heart": 1,
        "nws_c_noel_velvet": 4,
        "nws_c_noel_felt": 3,
        "nws_c_noel_stripes": 1,
        "nws_c_noel_pine": 1,
        "nws_c_noel_grid2": 2,
        "nws_c_noel_grid3": 3,
        "nws_c_noel_merry": 2,
        "nws_c_noel_argyle": 2,
        "nws_c_noel_navy": 1,
        "nws_c_noel_candy": 1,
        "nws_c_noel_snow": 3,
        "nws_c_noel_card": 4,
        "nws_c_noel_kraft": 2,
        "nws_c_tet_roofart": 1,
        "nws_c_tet_dinhmui": 2,
        "nws_c_tet_goat": 3,
        "nws_c_tet_roof4": 4,
        "nws_c_tet_chuc": 1,
        "nws_c_tet_hoiuc": 1,
        "nws_c_tet_oantuxi": 1,
        "nws_c_tet_zo": 1,
        "nws_c_tet_happy": 2,
        "nws_c_tet_giausang": 1,
        "nws_c_tet_roof": 1,
        "nws_c_tet_lantern": 2,
        "nws_c_tet_2027": 3,
        "nws_c_tet_blossom": 4,
        "nws_c_tet_lixi": 1,
        "nws_c_tet_firecracker": 2,
        "nws_c_le_bday4": 4,
        "nws_c_le_nhagiao": 1,
        "nws_c_le_mensred": 1,
        "nws_c_le_thayco": 1,
        "nws_c_le_mensgreen": 1,
        "nws_c_le_vanhoa": 1,
        "nws_c_le_kyquansan": 1,
        "nws_c_le_val142": 2,
        "nws_c_le_white143": 1,
        "nws_c_le_tn304": 1,
        "nws_c_le_ld15": 2,
        "nws_c_le_tn16": 3,
        "nws_c_le_trungthu": 1,
        "nws_c_le_kg59": 1,
        "nws_c_le_pn2010": 2,
        "nws_c_le_gs2412": 4,
        "nws_c_le_ny11": 1,
        "nws_c_le_teacher": 1,
        "nws_c_le_women": 2,
        "nws_c_le_birthday": 4,
        "nws_c_le_valentine": 2,
        "nws_c_le_midautumn": 1,
        "nws_c_le_graduation": 3,
        "nws_c_vui_khung": 1,
        "nws_c_vui_cobap": 1,
        "nws_c_vui_khi1": 1,
        "nws_c_vui_khi2": 1,
        "nws_c_vui_khi3": 1,
        "nws_c_vui_dungsai": 2,
        "nws_c_vui_baki": 1,
        "nws_c_vui_game": 4,
        "nws_c_vui_baki2": 1,
        "nws_c_beo_moonkitty": 1,
        "nws_c_beo_whale": 1,
        "nws_c_beo_bunnybow": 1,
        "nws_c_beo_batwink": 1,
        "nws_c_beo_whale2": 2,
        "nws_c_beo_ocean": 2,
        "nws_c_beo_bunnybear": 2,
        "nws_c_beo_sunshine": 3,
        "nws_c_beo_sweeties": 4,
        "nws_c_beo_phat1": 4,
        "nws_c_beo_phat2": 4,
        "nws_c_beo_phat3": 4,
        "nws_c_aes_phone": 3,
        "nws_c_aes_navystar": 3,
        "nws_c_aes_catgrass": 3,
        "nws_c_aes_bw1975": 2,
        "nws_c_aes_selflove": 1,
        "nws_c_aes_butterfly": 2,
        "nws_c_aes_denim": 2,
        "nws_c_vin_lips": 4,
        "nws_c_vin_happy": 4,
        "nws_c_vin_memory": 3,
        "nws_c_vin_saigon": 3,
        "nws_c_vin_plaid": 3,
        "nws_c_vin_stars": 3,
        "nws_c_vin_cowboy": 3,
        "nws_c_vin_babygirl": 3,
        "nws_c_vin_vinyl": 3,
        "nws_c_quote_1": 1,
        "nws_c_quote_2": 1,
        "nws_c_quote_3": 1,
        "nws_c_quote_4": 1,
        "nws_c_quote_5": 1,
        "nws_c_quote_6": 1,
        "nws_c_quote_7": 1,
        "nws_c_quote_8": 1,
        "nws_c_quote_9": 1,
        "nws_c_quote_10": 1,
    // </nawstore-compositions>
    };
    var compositionAliases = {
        "pb_strawberry": "frame_berry_days",
        "pb_vintage": "frame_happy_snap",
        "pb_galaxy": "frame_sky_diary",
        "photoboot": "frame_classic_pb",
        "photobooth": "photobooth_4cut"
    };

    function finish(value) {
        if (finished) return;
        finished = true;
        if (typeof clearTimeout === "function" && watchdog !== undefined) clearTimeout(watchdog);
        $done(value || {});
    }

    function diagnostic(stage, code) {
        // Only fixed codes and time are persisted. Never store request or configuration data.
        try {
            if (typeof $persistentStore !== "undefined" && typeof $persistentStore.write === "function") {
                $persistentStore.write(JSON.stringify({ stage: stage, code: code, timestamp: new Date().toISOString() }), "LOCKET_AI_STATUS");
            }
        } catch (ignored) {}
    }

    function pass(stage, code) {
        if (finished) return;
        diagnostic(stage, code);
        finish({});
    }

    function record(value) {
        return value !== null && typeof value === "object" && !Array.isArray(value);
    }

    // Avoid relying on the URL WebAPI, which is not present in every JSC runtime.
    function httpsUrl(value, allowQuery) {
        if (typeof value !== "string" || value.length > 8192 || value !== value.trim()) return null;
        var match = /^https:\/\/([^\/?#\s]+)(\/[^#\s]*)?$/i.exec(value);
        if (!match) return null;
        var authority = /^([a-z0-9](?:[a-z0-9.-]*[a-z0-9])?)(?::([0-9]{1,5}))?$/i.exec(match[1]);
        if (!authority) return null;
        var host = authority[1].toLowerCase();
        if (host.indexOf(".") < 0 || /^\d+(?:\.\d+){3}$/.test(host)) return null;
        if (!host.split(".").every(function (label) {
            return /^[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?$/i.test(label);
        })) return null;
        var port = authority[2] ? Number(authority[2]) : 443;
        if (port < 1 || port > 65535) return null;
        var path = match[2] || "/";
        if (!allowQuery && path.indexOf("?") !== -1) return null;
        return { origin: "https://" + host + (port === 443 ? "" : ":" + port), path: path };
    }

    function readImage(obj, fields) {
        if (!record(obj)) return "";
        for (var i = 0; i < fields.length; i++) {
            if (Object.prototype.hasOwnProperty.call(obj, fields[i]) && httpsUrl(obj[fields[i]], true)) {
                return obj[fields[i]];
            }
        }
        return "";
    }

    function readInputs(body) {
        var containers = [body, body.data];
        var arrays = [];
        var hasSingleField = false;
        for (var i = 0; i < containers.length; i++) {
            if (!record(containers[i])) continue;
            for (var j = 0; j < imageArrayFields.length; j++) {
                if (Object.prototype.hasOwnProperty.call(containers[i], imageArrayFields[j])) {
                    arrays.push(containers[i][imageArrayFields[j]]);
                }
            }
            for (var k = 0; k < imageFields.length; k++) {
                if (Object.prototype.hasOwnProperty.call(containers[i], imageFields[k])) hasSingleField = true;
            }
        }
        if (arrays.length) {
            // Reject ambiguous or invalid arrays as a whole, never silently discard a source.
            if (arrays.length !== 1 || hasSingleField || !Array.isArray(arrays[0])) return { code: "invalid_images" };
            var urls = arrays[0];
            if ((urls.length < 1 || urls.length > 4) || !urls.every(function (url) { return !!httpsUrl(url, true); })) {
                return { code: "invalid_images" };
            }
            return { imageUrls: urls, urls: urls };
        }
        var url = readImage(body, imageFields) || readImage(body.data, imageFields);
        return url ? { imageUrl: url, urls: [url] } : { code: "image_missing" };
    }

    function resolveComposition(value) {
        if (typeof value !== "string") return null;
        var id = value.trim().toLowerCase();
        if (!Object.prototype.hasOwnProperty.call(compositions, id)) {
            if (!Object.prototype.hasOwnProperty.call(compositionAliases, id)) return null;
            id = compositionAliases[id];
        }
        return { presetId: id, slotCount: compositions[id] };
    }

    function resolvePreset(value) {
        var id = value.trim().toLowerCase();
        var composition = resolveComposition(id);
        if (composition) return composition;
        // effectId lets the backend use a free local filter when one exists.
        if (Object.prototype.hasOwnProperty.call(prompts, id)) return { prompt: prompts[id], effectId: id };
        if (Object.prototype.hasOwnProperty.call(promptAliases, id)) {
            return { prompt: prompts[promptAliases[id]], effectId: promptAliases[id] };
        }
        return null;
    }

    function djb2(text) {
        var h = 5381;
        for (var i = 0; i < text.length; i++) h = ((h << 5) + h + text.charCodeAt(i)) >>> 0;
        return ("0000000" + h.toString(16)).slice(-8);
    }

    // Effect key for the selected filter, from its id or from its exact prompt text.
    function effectFor(containers, text) {
        for (var c = 0; c < containers.length; c++) {
            if (!record(containers[c])) continue;
            var ids = [containers[c].filterId, containers[c].filter_id];
            for (var n = 0; n < ids.length; n++) {
                if (typeof ids[n] !== "string" || !ids[n].trim()) continue;
                var r = resolvePreset(ids[n]);
                if (r && r.effectId) return r.effectId;
            }
        }
        var key = text ? promptHashes[djb2(text)] : undefined;
        return typeof key === "string" ? key : null;
    }

    function readPrompt(body) {
        var containers = [body, body.data];
        // A selected frame determines the operation even if native packets include prose.
        for (var c = 0; c < containers.length; c++) {
            if (!record(containers[c])) continue;
            var frame = resolveComposition(containers[c].filterId) || resolveComposition(containers[c].filter_id);
            if (frame) return frame;
        }
        var fields = ["prompt", "text_prompt", "instruction"];
        for (var i = 0; i < containers.length; i++) {
            if (!record(containers[i])) continue;
            for (var j = 0; j < fields.length; j++) {
                var value = containers[i][fields[j]];
                if (typeof value === "string" && value.trim()) {
                    var text = value.trim();
                    if (text.length > 4096) return { code: "prompt_too_long" };
                    var preset = resolvePreset(text);
                    if (preset) return preset;
                    // A machine key is not an editing instruction. Free-form text stays intact.
                    if (/^[a-z0-9:-]*_[a-z0-9_:-]*$/i.test(text)) return { code: "unknown_preset" };
                    var effect = effectFor(containers, text);
                    return effect ? { prompt: text, effectId: effect } : { prompt: text };
                }
            }
        }
        var hasId = false;
        for (var k = 0; k < containers.length; k++) {
            if (!record(containers[k])) continue;
            var ids = [containers[k].filterId, containers[k].filter_id];
            for (var n = 0; n < ids.length; n++) {
                if (typeof ids[n] !== "string" || !ids[n].trim()) continue;
                hasId = true;
                var resolved = resolvePreset(ids[n]);
                if (resolved) return resolved;
            }
        }
        return { code: hasId ? "unknown_preset" : "prompt_missing" };
    }

    // Capture helper: describe a value's SHAPE only (key names + value types),
    // never any value, so no photo, URL or token is ever recorded. Bounded depth.
    function probeSchema(v, depth) {
        var t = v === null ? "null" : (Object.prototype.toString.call(v) === "[object Array]" ? "array" : typeof v);
        if (t === "object") {
            if (depth <= 0) return "{...}";
            var out = [], keys = [];
            for (var k in v) { if (Object.prototype.hasOwnProperty.call(v, k)) keys.push(k); }
            for (var i = 0; i < keys.length && i < 30; i++) {
                out.push(String(keys[i]).slice(0, 40) + ":" + probeSchema(v[keys[i]], depth - 1));
            }
            return "{" + out.join(",") + "}";
        }
        if (t === "array") {
            if (!v.length) return "[]";
            if (depth <= 0) return "[..]";
            return "[" + v.length + "x " + probeSchema(v[0], depth - 1) + "]";
        }
        return t; // string / number / boolean / null — TYPE ONLY, never the value
    }

    function nativeResponse(outputUrl) {
        // Match Locket's real callable envelope, captured on-device:
        //   {result:{errors:[...], status:number, <image url field>}}
        // Success = empty errors + status 200. We supply every common image-url
        // field name so whichever one the app reads resolves to our output.
        return {
            response: {
                status: 200,
                headers: { "Content-Type": "application/json; charset=utf-8", "Cache-Control": "no-store" },
                body: JSON.stringify({ result: {
                    status: 200,
                    errors: [],
                    url: outputUrl, imageUrl: outputUrl, image_url: outputUrl,
                    outputUrl: outputUrl, output_url: outputUrl,
                    resultUrl: outputUrl, result_url: outputUrl,
                    filteredImageUrl: outputUrl, filtered_image_url: outputUrl,
                    mediaUrl: outputUrl, media_url: outputUrl
                } })
            }
        };
    }

    try {
        if (typeof $response !== "undefined" || typeof $request === "undefined" || !$request) return finish({});
        if (typeof $request.url !== "string" || !endpointPattern.test($request.url)) return finish({});
        diagnostic("request", "received");
        if ($request.method && String($request.method).toUpperCase() !== "POST") return pass("request", "unsupported_method");
        if (typeof $request.body !== "string" || !$request.body || $request.body.length > 65536) return pass("request", "invalid_body");
        if (typeof $persistentStore === "undefined" || typeof $persistentStore.read !== "function") return pass("configuration", "store_unavailable");

        // === One-time capture mode (read-only). When the status page turns probe on,
        // let the REAL Locket request go to Locket's own server untouched, and record
        // ONLY the request shape (key names + value types) so the real response shape
        // can be captured by nawstore-ai-probe.js. No value, photo, URL or token is kept. ===
        try {
            if (String($persistentStore.read("nawstore_probe") || "") === "1") {
                try {
                    var probeBody = JSON.parse($request.body);
                    $persistentStore.write(String(probeSchema(probeBody, 5)).slice(0, 800), "nawstore_ai_probe_req");
                } catch (ignoredProbeReq) {}
                diagnostic("probe", "passthrough");
                return finish({});
            }
        } catch (ignoredProbe) {}
        if (typeof $httpClient === "undefined" || typeof $httpClient.post !== "function" || typeof setTimeout !== "function") return pass("configuration", "runtime_unavailable");

        // NawStore: backend URL and app token are baked in. Users configure nothing.
        // The app token is a lightweight gate, NOT a secret. Real protection is the
        // server-side Gemini key, the Locket-only image host allowlist and rate limits.
        var endpoint = httpsUrl(BACKEND_ORIGIN, false);
        var token = APP_TOKEN;
        if (!endpoint) return pass("configuration", "endpoint_invalid");

        var body;
        try { body = JSON.parse($request.body); } catch (invalidJson) { return pass("input", "invalid_json"); }
        if (!record(body)) return pass("input", "invalid_json");
        var inputs = readInputs(body);
        if (inputs.code) return pass("input", inputs.code);
        var selected = readPrompt(body);
        if (!selected.prompt && !selected.presetId) return pass("input", selected.code);
        var composing = !!selected.presetId;
        if (composing && NAW_LOCKED[selected.presetId]) {
            var nawUser = "";
            try { nawUser = String($persistentStore.read("nawstore_username") || "").toLowerCase(); } catch (ignoredUser) {}
            if (NAW_ALLOWED.indexOf(nawUser) === -1) {
                diagnostic("result", "locked_frame");
                return finish(nativeResponse(BOOTH_CARDS + "locked.jpg"));
            }
        }
        if (!composing && inputs.imageUrls) return pass("input", "composition_required");
        if (composing && inputs.urls.length > selected.slotCount) return pass("input", "image_count_mismatch");
        // Multi-shot Photobooth: a frame with N slots collects N separate photos.
        // Shots 1..N-1 answer with a progress card ("Đã chụp K/N - ấn X để chụp tiếp");
        // the last shot composes all of them. Only the photo URLs Locket itself created
        // are kept, on this phone, for at most 10 minutes. No image data is stored.
        var boothShot = null;
        if (composing && selected.slotCount > 1 && inputs.urls.length === 1) {
            var shotUrl = inputs.urls[0], now = Date.now(), shots = [];
            try {
                var done = JSON.parse($persistentStore.read("nawstore_ai_last") || "null");
                // Locket retried the final shot: give back the finished frame.
                if (done && done.s === shotUrl && done.p === selected.presetId && now - done.t < 300000 &&
                    typeof done.u === "string" && httpsUrl(done.u, false)) {
                    diagnostic("result", "duplicate_reused");
                    return finish(nativeResponse(done.u));
                }
            } catch (ignoredDone) {}
            try {
                var session = JSON.parse($persistentStore.read("nawstore_pb_session") || "null");
                if (session && session.p === selected.presetId && Array.isArray(session.u) && now - session.t < 600000) {
                    shots = session.u.filter(function (u) { return typeof u === "string" && !!httpsUrl(u, true); }).slice(0, selected.slotCount - 1);
                }
            } catch (ignoredSession) {}
            if (shots.indexOf(shotUrl) === -1) shots.push(shotUrl);
            if (shots.length < selected.slotCount) {
                try { $persistentStore.write(JSON.stringify({ p: selected.presetId, u: shots, t: now }), "nawstore_pb_session"); } catch (ignoredSave) {}
                diagnostic("result", "booth_shot_" + shots.length + "_of_" + selected.slotCount);
                return finish(nativeResponse(BOOTH_CARDS + "shot_" + shots.length + "_of_" + selected.slotCount + ".jpg"));
            }
            try { $persistentStore.write("", "nawstore_pb_session"); } catch (ignoredClear) {}
            boothShot = shotUrl;
            inputs = { imageUrls: shots, urls: shots };
        }
        var backendBody = composing ? { presetId: selected.presetId } : { prompt: selected.prompt };
        if (!composing && selected.effectId) backendBody.effectId = selected.effectId;
        if (inputs.imageUrls) backendBody.imageUrls = inputs.imageUrls;
        else backendBody.imageUrl = inputs.imageUrl;

        // Duplicate guard: the same request (same photo + same effect) within 5 minutes
        // reuses the previous result instead of spending AI quota again. Only the
        // request fingerprint and the temporary result URL are stored - no image, no token.
        var fingerprint = String(djb2(JSON.stringify(backendBody)));
        try {
            var previous = JSON.parse($persistentStore.read("nawstore_ai_last") || "null");
            if (previous && previous.k === fingerprint && typeof previous.u === "string" &&
                Date.now() - previous.t < 300000 && httpsUrl(previous.u, false)) {
                diagnostic("result", "duplicate_reused");
                return finish(nativeResponse(previous.u));
            }
        } catch (ignoredPrevious) {}

        // HTTP client timeout is in seconds. The backend answers within ~40s; the
        // local guard stays just below the module's 60 seconds.
        watchdog = setTimeout(function () { pass("backend", "timeout"); }, 57000);
        diagnostic("backend", "started");
        $httpClient.post({
            url: endpoint.origin + (composing ? "/v1/images/compose" : "/v1/images/edit"),
            headers: { "Authorization": "Bearer " + token, "Content-Type": "application/json" },
            body: JSON.stringify(backendBody),
            timeout: 56,
            "auto-redirect": false,
            "auto-cookie": false
        }, function (error, response, data) {
            if (finished) return;
            try {
                if (error) return pass("backend", "transport_error");
                if (!response || Number(response.status || response.statusCode) !== 200) {
                    // Record an allowlisted backend error code only; never persist response bodies, keys or image URLs.
                    var detailCode = "http_error";
                    try {
                        var errorPayload = typeof data === "string" && data.length < 4096 ? JSON.parse(data) : null;
                        var errorCode = errorPayload && errorPayload.error && errorPayload.error.code;
                        var safeCodes = ["image_dns_failed","unsafe_image_host","unsafe_image_url","image_download_failed","unsupported_image","invalid_image","provider_unavailable","provider_rate_limited","generation_blocked","provider_rejected_request","invalid_provider_response","invalid_generated_image","not_configured","unauthorized","invalid_content_type","invalid_request","request_too_large","invalid_json","invalid_input","backend_busy","backend_rate_limited","internal_error","not_found","invalid_composition","unsupported_composition"];
                        if (typeof errorCode === "string" && safeCodes.indexOf(errorCode) !== -1) detailCode = "server_" + errorCode;
                    } catch (ignoredErrorResponse) {}
                    return pass("backend", detailCode);
                }
                if (typeof data !== "string" || data.length > 65536) return pass("backend", "invalid_response");
                var result;
                try { result = JSON.parse(data); } catch (invalidResponse) { return pass("backend", "invalid_response"); }
                var outputUrl = record(result) ? result.outputUrl : "";
                var output = httpsUrl(outputUrl, false);
                if (!output || output.origin !== endpoint.origin) return pass("backend", "invalid_output");
                if (!/^\/images\/[A-Za-z0-9_-]{24,128}\.(?:png|jpe?g|webp)$/.test(output.path)) return pass("backend", "invalid_output");
                for (var i = 0; i < inputs.urls.length; i++) {
                    var input = httpsUrl(inputs.urls[i], true);
                    if (output.origin === input.origin && output.path === input.path.split("?")[0]) return pass("backend", "unchanged_output");
                }
                if (composing) {
                    if (result.sourceImageCount !== inputs.urls.length || result.slotCount !== selected.slotCount ||
                        typeof result.expiresInSeconds !== "number" || result.expiresInSeconds <= 0 ||
                        result.expiresInSeconds % 1 !== 0) return pass("backend", "invalid_response");
                    diagnostic("result", result.sourceImageCount === 1 && result.slotCount > 1 ? "composition_single_source" : "composition_success");
                } else diagnostic("result", result.processing === "filter" ? "filter_success" : "success");
                try { $persistentStore.write(JSON.stringify({ k: fingerprint, u: outputUrl, t: Date.now(), s: boothShot, p: selected.presetId || null }), "nawstore_ai_last"); } catch (ignoredWrite) {}
                return finish(nativeResponse(outputUrl));
            } catch (error) {
                return pass("backend", "invalid_response");
            }
        });
    } catch (error) {
        return pass("request", "runtime_error");
    }
})();

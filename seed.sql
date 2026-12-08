INSERT INTO categories (name, slug) VALUES
    ('Electronics',     'electronics'),      -- id 1
    ('Home & Kitchen',  'home-kitchen'),     -- id 2
    ('Fashion',         'fashion'),          -- id 3
    ('Groceries',       'groceries'),        -- id 4
    ('Beauty & Care',   'beauty-care');      -- id 5

INSERT INTO products (name, description, price, stock, category_id) VALUES
    ('Wireless Bluetooth Earbuds', 'Compact earbuds with a charging case and up to 20 hours of battery life.', 2499, 25, 1),
    ('10000mAh Power Bank', 'Slim power bank with dual USB output. Keeps your phone going through load shedding.', 1899, 40, 1),
    ('LED Desk Lamp with USB Port', 'Adjustable lamp with three brightness levels and a built-in USB charging port.', 1650, 18, 1),
    ('Non-Stick Frying Pan 26cm', 'Durable non-stick pan, ideal for chapati, eggs and everyday cooking.', 1850, 30, 2),
    ('Electric Kettle 1.8L', 'Fast-boil stainless steel kettle with automatic shut-off.', 2200, 15, 2),
    ('Stainless Steel Lunch Box', 'Leak-proof, three-compartment lunch box for work or school.', 950, 50, 2),
    ('Canvas Backpack', 'Hard-wearing backpack with a padded laptop sleeve and two side pockets.', 2100, 22, 3),
    ('Cotton Crew-Neck T-Shirt', 'Soft 100% cotton tee, available for everyday wear.', 750, 60, 3),
    ('Kitenge Print Tote Bag', 'Handmade tote bag in vibrant kitenge fabric.', 1200, 0, 3),
    ('Kenyan AA Coffee Beans 500g', 'Medium-roast whole beans with bright, fruity notes.', 1100, 35, 4),
    ('Pure Natural Honey 1kg', 'Raw, unprocessed honey from local beekeepers.', 1400, 28, 4),
    ('Highland Tea Leaves 500g', 'Strong, full-flavoured black tea from the Kenyan highlands.', 450, 80, 4),
    ('Shea Butter Body Lotion 400ml', 'Deeply moisturising lotion for dry skin.', 850, 45, 5),
    ('Coconut Hair Oil 250ml', 'Light nourishing oil for hair and scalp.', 650, 38, 5);
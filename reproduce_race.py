import asyncio
import os
import aiosqlite
from bot.database import Database

DB_PATH = "test_race_condition.db"

async def race_condition_test():
    if os.path.exists(DB_PATH):
        os.remove(DB_PATH)
    
    db = Database(DB_PATH)
    await db.init_db()
    
    # 1. Create Salon
    async with aiosqlite.connect(DB_PATH) as conn:
        cursor = await conn.execute("INSERT INTO salons (name) VALUES ('Test Salon')")
        salon_id = cursor.lastrowid
        await conn.commit()
        
    # 2. Create Master
    master_id = await db.add_master(salon_id, "Test Master", "General", "09:00", "18:00")
    
    # 3. Create Service
    async with aiosqlite.connect(DB_PATH) as conn:
        cursor = await conn.execute("INSERT INTO services (salon_id, name, duration, price) VALUES (?, ?, ?, ?)", 
                                  (salon_id, "Test Cut", 60, 100))
        service_id = cursor.lastrowid
        await conn.commit()

    # 4. Attempt concurrent bookings
    booking_data = {
        'client_telegram_id': 123,
        'client_name': 'Tester',
        'client_phone': '+996555555555',
        'master_id': master_id,
        'service_id': service_id,
        'booking_datetime': '2025-01-01 10:00:00',
        'date': '2025-01-01',
        'time': '10:00'
    }
    
    # Simulate what handlers/client.py does: check then create
    async def attempt_booking(user_id):
        # 4a. Check availability
        is_available = await db.is_slot_available(
            booking_data['master_id'],
            booking_data['booking_datetime'],
            60 # duration
        )
        
        if is_available:
            # Simulate slight delay between check and insert to make race more likely
            await asyncio.sleep(0.1) 
            try:
                booking_id = await db.create_booking({
                    **booking_data,
                    'client_telegram_id': user_id
                })
                return booking_id
            except Exception as e:
                print(f"Booking failed: {e}")
                return None
        return None

    # Run two attempts concurrently
    results = await asyncio.gather(
        attempt_booking(111),
        attempt_booking(222)
    )
    
    print(f"Booking results: {results}")
    
    # Check current bookings
    async with aiosqlite.connect(DB_PATH) as conn:
        async with conn.execute("SELECT count(*) FROM bookings") as cursor:
            count = (await cursor.fetchone())[0]
            print(f"Total bookings: {count}")
            if count > 1:
                print("RACE CONDITION CONFIRMED: Double booking occurred!")
            else:
                print("No double booking (race condition might have been missed due to timing)")

    # Cleanup
    if os.path.exists(DB_PATH):
        os.remove(DB_PATH)

if __name__ == "__main__":
    asyncio.run(race_condition_test())

# import orhelper  # Unused dependency
# from orhelper import OpenRocketInstance, Helper

def run_openrocket_simulation(ork_file_path):
    # 1. Point to your MODIFIED jar file
    jar_path = "path/to/your/modified/OpenRocket.jar"
    
    # 2. Start the Java Virtual Machine
    with OpenRocketInstance(jar_path) as instance:
        orh = Helper(instance)
        
        # 3. Load your .ork design
        doc = orh.load_doc(ork_file_path)
        
        # 4. Get the first simulation in the file and run it
        sim = doc.getSimulations().get(0)
        orh.run_simulation(sim)
        
        # 5. Extract the data you want for your GCS
        # We'll get Time and Altitude
        data = orh.get_timeseries(sim, ['TIME', 'ALTITUDE'])
        
        return data

# Example usage:
# results = run_openrocket_simulation("my_rocket_design.ork")
# print(results['ALTITUDE'])
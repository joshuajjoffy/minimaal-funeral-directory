i want a code that will add all the json into the sql db without changing anything 

this is the list of column 

id



name



address



city



state



zip_code



country



price_range



rating



detail_url



image_url



listing_state



scraped_at



in the initial db add the json files according to this and keep only these as the columns 

output 1 



i have the db and it have many deplucates and i want to remove them by using "detail_url" and "address" columns remove all deplucates (save information in columns where it is null ) 

output2



 i have a db called "raw_minimaal_homes" which has depulacates and i have a logic use it " if 60 % of the name is same and if 1 of them doesnt have website remove it "

output3 



i want to perform 1 more operation on the db 

for all the "zip_code" is null 

if the address is like this "3989 Terry Rd , Jackson,  39212-5266, US" then "zip_code" ="39212" (first 5 numbers from 2nd last comma) 

if the address is like this "{'street': '326 Terry St.', 'locality': 'Longmont', 'region': 'CO', 'postalCode': '80501', 'country': None} " then "zip_code" ="80501" (last 5 numbers before the last comma) 

output 4



write a code to add state names using the zip code us 

output 5 



write the code for the server file included the logic to handle Search and Map Filtering (State) using FastAPI



write the code for a static/index.html file using TailwindCSS and a lightweight SVG map else "State Grid Selector "that communicates with my main.py backend. 


done
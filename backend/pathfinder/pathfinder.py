import networkx as nx
import math
import string

class Node:
    def __init__(self, ID: str, name: str, latitude: float, longitude: float, Type: str):
        self.ID = ID
        self.name = name
        self.latitude = latitude
        self.longitude = longitude
        self.Type = Type
# maybe set up a map per node class that states the type of connection between nodes



class Connection:
    def __init__(self, ID: str, From: str, To: str, dist: float, Type: str):
        self.ID = ID
        self.From = From
        self.To = To
        self.dist = dist
        self.Type = Type




def checker(line, word):
    i = 0;
    for letter in line:
        if i == len(word):
                return "good";
        if letter == word[i] and i < len(word):
            i = i + 1
        else:
            i = 0;
    return "bad"

def contents(line, word):
    i = 0;
    final = ""
    checker = 0
    for letter in line:

        if checker == 1:
            if letter == ',' or letter == '"':
                return final
            final = final + letter
        else:
            if i+1 == len(word):
                checker = 1
            else:
                if letter == word[i]:
                    i = i + 1
                else:
                    i = 0;
    return "null"

def corddif(lat1,long1,lat2,long2):
    final = 0
    flat = 0
    flong = 0
    if(lat1 > lat2): # gets diffrence in latitude
        flat = lat1 - lat2
    else:
        flat = lat2 - lat1


    if(long1 > long2): # gets diffrence in longitude
        flong = long1 - long2
    else:
        flong = long2 - long1

    final = math.sqrt(flat*flat + flong*flong) # a^2 + b^2 = c^2

    return final

def noneinlist(name,lister):
    for thing in lister:
        if(thing == name):
            return 1

    return 0

def wordinarray(word,array):

    i = 0
    while (i < len(array)):
        if(array[i] == word):
            return 1
        i = i + 1
    return 0


def findnode(curname,nextarray,nodearray,helperlist,allconnections,invalid, desirednodes): # in the future, replace this with a array or vecotr of stings of invalid paths
    final = "NULL"
    dis = 99999
    newdis = 100000

    # find every node connected to name using nextarray

    for helper in nextarray:
        # next array is all of the nodes names for possible nexts


        for helper2 in desirednodes:
            if(not noneinlist(helper,helperlist)):
            # make a loop through all the nodes in desirednodes, and get the distance between each of them and the current node helper
                if(not wordinarray(allconnections[helper+curname].Type,invalid)):
                    newdis = corddif(nodearray[helper].latitude,nodearray[helper].longitude,nodearray[helper2].latitude,nodearray[helper2].longitude)
                #print(newdis)
                    if(dis > newdis):
                        final = helper
                        dis = newdis

    return final


# to-do list
# rewrite the code that parses the json file
#   specfically when shit is poorly written to acomidate for human stupididty
# write code to find the shortest path
#   basically after finding the first possible path, restarrt the current path thing, and add the second to last path to the forbiden path code.
#   maybe make an array of possible paths people could choose from
# make it store all the id's that share the same name in a singular array per name
#   additionally, for the distance job, make it check every loaction in the name array for the destination your trying to get to.



# THE CODE STARTS HERE FUCK FACE





# put stuff below here




G = nx.Graph() # this is the whole graph, like where all of the nodes and connections and other things do there node connection things

allnodes = {} # this is a map of all of the nodes, sorted by there ID; basically you put in a nodes ID, and then you can find the node and information in this map

allconnections = {} # this is the same thing as the allnodes map, but for connections

fp = open(input("put location file json here: ")) # for testing just replace this with "loctest1.json"

finder = ("id","name","lat","long","type")
finderadds = ('":"', '":"', '":',  '":', '":"')
# if the line is "thing": "contents",
# it would be 'thing' and '": "'
i = 0





# how this works is that goes through the entire file line by line, and then uses the process created above related to finding words in a json file to find key information using the parmaeters described below.
# when its gets all of the information, it adds all of these information to the node class type, and also makes a node on the graph with the node id
for line in fp:

    # makes a list of all of the necesary information
    helper = ["null","null","0","0","null"]
    while i < len(finder):
        result = "null"
        status = checker(line, finder[i])
        if status == "good":

            result = contents(line, finder[i] + finderadds[i] )
            #print(result)
            # gets a stores information in lit
            helper[i] = result

        if result == "null":
            break
        #print(finder[i] + ": " + result)
        i = i + 1
    if(i == len(finder)):
        # uses information in list to make node
        final = Node(helper[0],helper[1],float(helper[2]),float(helper[3]),helper[4])


        allnodes[helper[0]] = final # stores it by id
        G.add_node(helper[0]) # this uses the id of the ndoe to add it to the graph
        # these work in tandem, you use the graph to find nodes of certain ids (like nodes connected to a certain point), and then search those ids on the map to find all of the information
        # were doing it like this, because i am unsure how to store informatation dirrectly on the nodes themselves, and this just allows for easy access of the information without needing to search through the nodes


    i = 0


fp2 = open(input("put connection file json here: ")) # for testing purposes use "pathtest1.json"

finder = ("id","from","to","dist","type")
finderadds = ('":"', '":"', '":"',  '":', '":"')
# if the line is "thing": "contents",
# it would be 'thing' and '": "'
i = 0

for line in fp2:
    helper = ["null","null","null","0","null"]
    while i < len(finder):
        result = "null"
        status = checker(line, finder[i])
        if status == "good":
            result = contents(line, finder[i] + finderadds[i] )
            helper[i] = result
        if result == "null":
            break
        #print(finder[i] + ": " + result)
        i = i + 1
    if(i == len(finder)):
        final = Connection(helper[0],helper[1],helper[2],float(helper[3]),helper[4])
        allconnections[helper[1]+helper[2]] = final
        allconnections[helper[2]+helper[1]] = final

        G.add_edge(helper[1],helper[2]) # connects nodes based off of ids, because thats how the nodes are leabeld in the graph

        # this works simaller to the node creation process, but instead of storing the connection by ids, we store by ids of both nodes twice.
        # this is because the connections themselves cant really have information dirrectly stored with them
        # so this is a work around that allows you to access the information you want to get, but with the information you would already have access to.

    i = 0






# a rough explanation of how the path finding algorythm works is as follows:
    # first you give a starting ID, and a ending name.



current = "NULL"

restriction = "NULL"

start = "NULL"

endname = "NULL"


pathtaken = [] # the list of the current nodes it has been to for printing purposes


forbiddennodes = [] # this is to store all nodes it was to in previouse interations
# maybe in the future, make a profile system that stores these dead end by default for specific people



#start = input("where are you? ")
#end = input("where do you want to go? ")

start = input("put starting node id here: ") # you put the id here
# hpoefully in the future it will read this from a text file thats made from the frontend part


end =  input("put end position name here (not node id, the name of it): ")
# same comment, hopefully in the future you can remake this to take a thing from the front end, like a text file or something that could then be processed

invalid = {}
invalid[0] = "construction"

desirednodes = []

for noder in allnodes:
    if(allnodes[noder].name == end):
        desirednodes.append(allnodes[noder].ID)

for helpest in desirednodes:
    print(helpest)




curname = start

curnode = allnodes[start]

pathtaken.append(curname)


while(not wordinarray(curname, desirednodes)):
    # curname to the path here

    #print("current nodes name: " + curname)

    connectednodes = list(G.adj[curname])
    #print("connected nodes: {")
    #print(connectednodes)
    #print("}")

    helperlist = pathtaken + forbiddennodes

    nextnodename = findnode(curname,connectednodes,allnodes,helperlist,allconnections,invalid,desirednodes)
    # ADD IN A SYSTEM TO ACOMIDATE FOR POTENTIAL DOUBLING BACK
    # BASICALLY MAKE IT SO IS STORES ALL NODES IT HAS BEEN TO, AND THEN DOSENT GO TO A NODE IF IT ALREADY HAS BEEN THERE, and also the forbidden nodes

    if(nextnodename == "NULL"):
        #print("the best connected node: " + nextnodename)

        forbiddennodes.append(curname)

        if(start == curname):
            print("yeah that aint happening")
            break


        curname = start
        curnode = allnodes[start]
        pathtaken = []
    else:
        #print("the best connected node: " + nextnodename)

        curname = nextnodename
        curnode = allnodes[nextnodename]
        pathtaken.append(curname)



print("final path from start to finish is: ")
print(pathtaken)

# when reaches dead end; restart the process, even emptying the pathtaken list, but add the last node that it got stuck at to forbiddennodes




# make an A* algorythm



# basically get a node; find all the nodes that are connected to it; then calculated the diffrence between each of those nodes, and the destination node.
# remove any nodes that are invalid, so if stairs are invalid, then dont include those types of nodes.




#start = input("starting point here: ")
#end = input("ending point here: ")
#restrictions = input("restrictions: ")

#done = False



#print(list(G.nodes))

#print(list(G.edges))


























-- Build a private child of an existing gameplay canvas. Never replace a HUD
-- module, grab input, change the cursor or change the visibility of the host.
return function(api)
    local field,call=api.field,api.call
    local function alive(o) return call(o,"IsValid")==true end
    local function canvas(host)
        if not alive(host) then return end
        local root=field(host,"RootPanel") or call(host,"GetRootWidget")
        if alive(root) and call(root,"IsA",UE.UCanvasPanel) then return root end
        local node=field(host,"Txt_UIDContent")
        local parent
        for _=1,12 do
            if not alive(node) then break end
            if call(node,"IsA",UE.UCanvasPanel) then parent=node end
            node=call(node,"GetParent")
        end
        return parent
    end
    local function findHost()
        for _,asset in ipairs({"UMG_Common_BottomPlayerInfo","UMG_Navigation_TrackPanel","UMG_Common_Operation"}) do
            local host=call(_SP.UIManager,"GetUserWidgetByAssetName",asset)
            local parent=canvas(host)
            if parent and call(host,"IsVisible")~=false then return host,parent,asset end
        end
    end
    local function color(r,g,b,a) return UE.FLinearColor(r,g,b,a or 1) end
    local function tint(c)
        local entry=UE.FSlateColor()
        entry.SpecifiedColor=c
        return entry
    end
    local panel,host,root,paint,queued
    local step="host"
    local function close()
        local old=panel
        panel,host,root,paint,queued=nil,nil,nil,nil,nil
        if alive(old) then
            call(old,"SetVisibility",UE.ESlateVisibility.Collapsed)
            call(old,"RemoveFromParent")
        end
    end
    local function showing()
        return alive(panel) and alive(host) and alive(root) and call(panel,"GetParent")==root
            and call(host,"IsVisible")~=false and call(panel,"IsVisible")~=false
    end
    local function open()
        local asset
        step="host"
        host,root,asset=findHost()
        if not root then return "no canvas" end
        step="viewport"
        local layout=UE.UWidgetLayoutLibrary
        local screen=layout.GetViewportSize(host)
        local scale=layout.GetViewportScale(host)
        if not (scale>0 and screen.X>0 and screen.Y>0) then return "no viewport" end
        local w,h=screen.X/scale,screen.Y/scale
        local s=math.min(1.12,(w-32)/440,(h-36)/488)
        if s<0.6 then return "viewport too small" end
        local visible=UE.ESlateVisibility
        local function place(parent,child,x,y,width,height,z)
            local slot=assert(parent:AddChild(child))
            slot:SetPosition(UE.FVector2D(x*s,y*s))
            slot:SetSize(UE.FVector2D(width*s,height*s))
            slot:SetZOrder(z)
            return slot
        end
        local function make(kind)
            return assert(UE.NewObject(kind,host))
        end
        step="canvas"
        panel=make(UE.UCanvasPanel)
        local own=panel
        panel:SetVisibility(visible.SelfHitTestInvisible)
        local ink=color(.91,.93,.95)
        local dim=color(.53,.64,.76)
        local gold=color(1,.66,.28)
        local teal=color(.19,.89,.73)
        local tile=color(.031,.061,.099)
        local focus=color(.035,.145,.16)
        local shade=color(.105,.156,.211)
        local function box(x,y,width,height,c,z)
            local img=make(UE.UImage)
            img:SetVisibility(visible.HitTestInvisible)
            img:SetColorAndOpacity(c)
            local slot=place(panel,img,x,y,width,height,z or 1)
            return img,slot
        end
        local function text(content,x,y,width,size,c,center)
            local label=make(UE.UTextBlock)
            label:SetVisibility(visible.HitTestInvisible)
            local font=label.Font
            local base=field(field(host,"Txt_UIDContent"),"Font")
            if field(base,"FontObject") then
                font.FontObject=base.FontObject
                font.TypefaceFontName=base.TypefaceFontName
            end
            font.Size=math.floor(size*s*.75+.5)
            label:SetFont(font)
            label:SetColorAndOpacity(tint(c))
            if center then label:SetJustification(UE.ETextJustify.Center) end
            label:SetText(content)
            place(panel,label,x,y,width,size+12,5)
            return label
        end
        -- Callbacks enqueue a local action. Only the validated gameplay tick
        -- consumes it. Late events from an old widget cannot affect a new one.
        local function emit(action,value)
            if panel==own then queued={action,value} end
        end
        local function button(content,x,y,width,action,base,fg)
            local bg=box(x,y,width,36,base or tile)
            local label=text(content,x,y+7,width,17,fg or ink,true)
            local b=make(UE.UButton)
            b:SetBackgroundColor(color(0,0,0,0))
            b:SetVisibility(visible.Visible)
            b.OnClicked:Add(host,function() emit(action) end)
            place(panel,b,x,y,width,36,8)
            return {bg,label}
        end
        step="background"
        box(0,0,440,488,color(.007,.016,.034,.98),0)
        box(0,0,440,2,gold)
        box(22,24,3,44,gold)
        step="labels"
        text("C E N S O R   T O G G L E",36,16,294,13,gold)
        text("Camera angles",34,35,303,27,ink)
        step="buttons"
        button("Close",334,25,84,"close")
        local presets={}
        for i,k in ipairs({"default","lower","custom"}) do
            presets[k]=button(({"Game default","Lower","Custom"})[i],22+(i-1)*134,85,128,k)
        end
        local hint=text("",22,133,400,15,dim)
        local rows,editing={},false
        local function row(id,y,title,help,min)
            local r={min=min}
            text(title,22,y,240,19,ink)
            r.value=text("",305,y,113,19,teal,true)
            text(help,22,y+26,395,15,dim)
            button("-",22,y+53,39,id.."-")
            button("+",379,y+53,39,id.."+")
            -- Some clients do not expose USlider. Keep the buttons, keyboard
            -- and a visible progress track available in those clients.
            local ok,bar=pcall(function()
                local slider=make(UE.USlider)
                slider:SetVisibility(visible.Visible)
                slider:SetSliderBarColor(shade)
                slider:SetSliderHandleColor(teal)
                slider.OnValueChanged:Add(host,function(sender,v)
                    if v==nil and type(sender)=="number" then v=sender end
                    if not editing and type(v)=="number" and v>=0 and v<=1 then
                        emit(id,math.floor(min+v*(89-min)+.5))
                    end
                end)
                place(panel,slider,73,y+54,294,34,7)
                return slider
            end)
            if ok then r.slider=bar else
                box(74,y+69,292,5,shade)
                local _,slot=box(74,y+69,2,5,teal,2)
                r.track=slot
            end
            rows[id]=r
        end
        step="controls"
        row("low",165,"Low angle","Look up farther from below.",35)
        row("high",268,"High angle","Look down farther from above.",60)
        box(22,371,396,1,shade)
        button("Reset",22,385,124,"default")
        button("Apply",285,385,133,"apply",gold,color(.02,.035,.05))
        local _,focusSlot=box(11,85,3,36,gold,6)
        local note=text("",22,430,398,14,teal)
        text("Alt + click    |    Arrows adjust    |    End applies    |    F9 closes",22,456,406,14,dim)
        paint=function(data,focusIndex,message)
            editing=true
            for key,widgets in pairs(presets) do
                widgets[1]:SetColorAndOpacity(data.mode==key and focus or tile)
                widgets[2]:SetColorAndOpacity(tint(data.mode==key and teal or dim))
            end
            hint:SetText(({default="Use the game's original angle limits.",
                lower="Look up farther. Keep the usual overhead view.",
                custom="Extend either limit without reducing your usual range."})[data.mode])
            for id,r in pairs(rows) do
                local value=data[id]
                r.value:SetText(("%d°"):format(value))
                local t=(value-r.min)/(89-r.min)
                if r.slider then r.slider:SetValue(t)
                else r.track:SetSize(UE.FVector2D(math.max(2,292*t)*s,5*s)) end
            end
            focusSlot:SetPosition(UE.FVector2D(11*s,({85,218,321})[focusIndex]*s))
            note:SetText(message)
            editing=false
        end
        step="attach"
        place(root,panel,math.min(28,(w/s-440)/2),(h/s-488)/2,440,488,1020)
        step="refresh"
        return asset..(rows.low.slider and " slider" or " steps")
    end
    return {
        open=open,close=close,showing=showing,step=function() return step end,
        ready=function() return paint~=nil end,
        refresh=function(data,index,note) if paint then paint(data,index,note) end end,
        take=function() local q=queued;queued=nil;if q then return q[1],q[2] end end
    }
end
